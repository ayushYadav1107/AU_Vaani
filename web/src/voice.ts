// Vaani's ears and voice: everything that touches the microphone, speech recognition and speech synthesis.
//
// * Listens in several languages at once (one recogniser each, on the same audio); the backend keeps the one that fits.
// * Hands-free: the microphone stays open for the whole call. She listens whenever she isn't talking, and stops
//   talking when the caller starts (measured loudness against her own echo).
// * Starts fast: the browser's online voices take about 2 s to connect the first time, so that is done early, in silence.
//
// Recognition and voices are the browser's own. Chrome and Edge may send audio to their speech service.

export type Heard = { lang: string; text: string }[];
type Handlers = {
  onInterim: (text: string) => void;
  onHeard: (all: Heard) => void;
  onSilence: () => void;             // the recognisers gave up without hearing anything
  onInterrupt: () => void;           // the caller spoke over Vaani
  onSpeaking: (on: boolean) => void;
  onProblem: (message: string) => void;  // the microphone can't be used
};

const SR: any = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
export const canListen = !!SR;
export const ALL = ["en-IN", "hi-IN", "gu-IN"];

const FRAME = 40;          // ms between loudness readings
const INTERRUPT_MS = 200;  // how long the caller must talk over her before she stops
const PREROLL = 0.5;       // seconds of audio kept, so the first word of an interruption isn't lost
const WAIT_FOR_OTHERS = 450;  // ms to wait for slower recognisers after the first one finishes

export class Voice {
  level = 0;               // loudness now, 0 to 1
  private h: Handlers;
  private ctx: AudioContext | null = null;
  private stream: MediaStream | null = null;
  private late: MediaStream | null = null;  // the same audio, PREROLL seconds later
  private meter = 0;
  private recs: any[] = [];
  private round = 0;       // guards against events from an earlier listen()
  private several = true;  // can this browser run several recognisers on one track?
  private talking = false;
  private talkedSince = 0;
  private floor = 0.01;    // room noise
  private echo = 0;        // how loud Vaani's own voice comes back through the microphone
  private over = 0;        // ms of caller speech while she talks
  private warmed = false;
  private ringing: { stop: () => void } | null = null;
  private utter = 0;
  interruptible = true;
  pace = 1;                // speaking speed the caller asked for

  constructor(h: Handlers) { this.h = h; }
  set handlers(h: Handlers) { this.h = h; }

  // ------------------------------------------------------------ speaking
  /** Connect the online voice before it is needed. Browsers ignore it until the visitor has clicked something on this site. */
  warm() {
    if (this.warmed || !("speechSynthesis" in window) || speechSynthesis.speaking) return;
    this.warmed = true;
    speechSynthesis.getVoices();
    const u = new SpeechSynthesisUtterance("ji"); u.volume = 0; u.lang = "hi-IN"; u.voice = pickVoice("hi-IN");
    u.onerror = () => { this.warmed = false; };  // not allowed before the first click on this site: try again then
    speechSynthesis.speak(u);
  }

  /** Speak a reply. onStart fires when sound really begins. */
  speak(text: string, lang: string, onStart?: () => void, onEnd?: () => void) {
    if (!("speechSynthesis" in window)) { onEnd?.(); return; }
    this.hush();
    this.warmed = true;
    const id = ++this.utter;
    const { say, voice, tag } = spoken(text, lang);
    const u = new SpeechSynthesisUtterance(say);
    u.voice = voice; u.lang = tag; u.rate = 1.04 * this.pace;
    let begun = false, over = false;
    const finish = () => {
      if (over || id !== this.utter) return;
      over = true; clearInterval(keep); clearTimeout(limit);
      this.talking = false; this.h.onSpeaking(false); onEnd?.();
    };
    u.onstart = () => {
      if (begun || id !== this.utter) return;
      begun = true; this.talking = true; this.talkedSince = performance.now(); this.echo = 0; this.over = 0;
      this.h.onSpeaking(true); onStart?.();
    };
    u.onend = u.onerror = finish;
    const keep = setInterval(() => { if (speechSynthesis.speaking) { speechSynthesis.pause(); speechSynthesis.resume(); } }, 10_000);  // Chrome's online voices stop after about 15 s otherwise
    const limit = setTimeout(finish, 9_000 + (say.length * 110) / this.pace);  // some voices never report the end
    speechSynthesis.speak(u);
  }

  /** Stop talking at once. */
  hush() {
    this.utter++;
    this.stopRing();
    if ("speechSynthesis" in window && (speechSynthesis.speaking || speechSynthesis.pending)) speechSynthesis.cancel();
    if (this.talking) { this.talking = false; this.h.onSpeaking(false); }
  }
  get isTalking() { return this.talking; }

  // ------------------------------------------------------------ small sounds
  private audio() { this.ctx ??= new AudioContext(); if (this.ctx.state === "suspended") void this.ctx.resume(); return this.ctx; }

  /** Ringing tone as on an Indian phone line, until stopRing() or 5 seconds. */
  ring() {
    this.stopRing();
    const c = this.audio(), out = c.createGain(), t = c.currentTime + 0.02;
    out.gain.value = 0; out.connect(c.destination);
    const osc = [400, 425].map((f) => { const o = c.createOscillator(); o.frequency.value = f; o.connect(out); o.start(t); return o; });
    for (let k = 0; k < 2; k++) for (const on of [0, 0.6]) { out.gain.setTargetAtTime(0.05, t + k * 3 + on, 0.01); out.gain.setTargetAtTime(0, t + k * 3 + on + 0.4, 0.02); }
    osc[0].stop(t + 5); osc[1].stop(t + 5);
    this.ringing = { stop: () => { out.gain.cancelScheduledValues(0); out.gain.setTargetAtTime(0, c.currentTime, 0.02); osc.forEach((o) => o.stop(c.currentTime + 0.15)); } };
  }
  stopRing() { this.ringing?.stop(); this.ringing = null; }

  chime(kind: "done" | "refused" | "hangup") {
    const notes = { done: [659, 988], refused: [233, 185], hangup: [480, 360] }[kind];
    const c = this.audio();
    notes.forEach((f, i) => {
      const o = c.createOscillator(), g = c.createGain(), t = c.currentTime + i * 0.11;
      o.type = kind === "refused" ? "triangle" : "sine"; o.frequency.value = f; o.connect(g).connect(c.destination);
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.06, t + 0.015); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.32);
      o.start(t); o.stop(t + 0.35);
    });
  }

  // ------------------------------------------------------------ microphone
  get micOpen() { return !!this.stream; }

  /** Ask for the microphone and keep it open. Returns false if the caller says no. */
  async openMic() {
    if (this.stream) return true;
    if (!SR) { this.h.onProblem("Speaking needs Chrome or Edge. You can type instead."); return false; }
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    } catch {
      this.h.onProblem("The microphone is blocked. Allow it with the icon next to the address, then try again."); return false;
    }
    const c = this.audio(), src = c.createMediaStreamSource(this.stream);
    const an = c.createAnalyser(); an.fftSize = 1024; src.connect(an);
    const d = c.createDelay(1); d.delayTime.value = PREROLL; const dest = c.createMediaStreamDestination(); src.connect(d).connect(dest);
    this.late = dest.stream;
    const buf = new Float32Array(an.fftSize);
    this.meter = window.setInterval(() => {
      an.getFloatTimeDomainData(buf);
      let sum = 0; for (const v of buf) sum += v * v;
      this.measure(Math.sqrt(sum / buf.length));
    }, FRAME);
    return true;
  }

  closeMic() {
    this.stopListening();
    clearInterval(this.meter);
    this.stream?.getTracks().forEach((t) => t.stop());
    this.stream = this.late = null; this.level = 0;
  }

  private measure(rms: number) {
    this.level = Math.min(1, rms * 6);
    if (!this.talking) { this.floor += (Math.min(rms, 0.05) - this.floor) * (rms < this.floor ? 0.3 : 0.01); return; }
    // She is talking. Learn how loud her echo is, then look for something clearly louder that lasts.
    const since = performance.now() - this.talkedSince;
    if (since < 500) { this.echo = Math.max(this.echo, rms); return; }
    const loud = rms > Math.max(0.03, this.floor * 4, this.echo * 1.8);
    if (!loud) this.echo = Math.max(this.echo * 0.995, Math.min(rms, 0.2));
    this.over = loud ? this.over + FRAME : Math.max(0, this.over - FRAME / 2);
    if (this.interruptible && this.over >= INTERRUPT_MS) { this.over = 0; this.h.onInterrupt(); }
  }

  // ------------------------------------------------------------ listening
  get isListening() { return this.recs.length > 0; }

  /** Listen for one sentence in all given languages. `show` is the one whose words appear while the caller is talking. */
  listen(langs: string[], show: string, fromInterrupt = false) {
    if (!this.stream) return;
    this.stopListening();
    const round = ++this.round, use = this.several ? langs : [langs.includes(show) ? show : langs[0]];
    const got = new Map<string, string>(), partial = new Map<string, string>(), open = new Set(use);
    let timer = 0, aborted = 0;
    const done = () => {
      if (round !== this.round) return;
      clearTimeout(timer);
      for (const [l, t] of partial) if (!got.has(l) && t.trim()) got.set(l, t);  // a slower recogniser's best guess so far
      this.stopListening();
      if (got.size) this.h.onHeard([...got].map(([lang, text]) => ({ lang, text })));
      else if (aborted === use.length - 1 && use.length > 1 && this.several) { this.several = false; this.listen(langs, show); }  // only one at a time here
      else this.h.onSilence();
    };
    const track = (fromInterrupt ? this.late : this.stream)!.getAudioTracks()[0];
    for (const lang of use) {
      const r = new SR();
      r.lang = lang; r.interimResults = true; r.continuous = false;
      r.onresult = (e: any) => {
        if (round !== this.round) return;
        let fin = "", now = "";
        for (const x of e.results) x.isFinal ? (fin += x[0].transcript) : (now += x[0].transcript);
        partial.set(lang, fin || now);
        if (lang === show || use.length === 1) this.h.onInterim(fin || now);
        if (fin.trim()) { got.set(lang, fin.trim()); if (!timer) timer = window.setTimeout(done, WAIT_FOR_OTHERS); if (got.size === open.size) done(); }
      };
      r.onerror = (e: any) => {
        if (round !== this.round) return;
        if (e.error === "aborted") aborted++;
        if (["not-allowed", "service-not-allowed", "audio-capture"].includes(e.error)) { this.h.onProblem("The browser wouldn't start speech recognition. You can type instead."); this.closeMic(); }
        if (e.error === "network") { this.h.onProblem("Speech recognition needs an internet connection. You can type instead."); this.closeMic(); }
      };
      r.onend = () => { if (round !== this.round) return; if (!got.has(lang)) open.delete(lang); if (!open.size || (got.size && got.size === open.size)) done(); };
      try { this.several ? r.start(track.clone()) : r.start(); this.recs.push(r); } catch { open.delete(lang); this.several = false; }
    }
    if (!this.recs.length) { if (use.length > 1) this.listen(langs, show); else this.h.onSilence(); }
  }

  stopListening() {
    this.round++;
    const old = this.recs; this.recs = [];
    for (const r of old) { r.onresult = r.onerror = r.onend = null; try { r.abort(); } catch { /* already over */ } }
  }
}

// ---------------------------------------------------------------- voices
const NICE = [/natural/i, /swara|neerja|dhwani/i, /google/i, /female|heera|kalpana|zira/i];
function pickVoice(tag: string): SpeechSynthesisVoice | null {
  const all = "speechSynthesis" in window ? speechSynthesis.getVoices() : [];
  const same = all.filter((v) => v.lang.replace("_", "-") === tag), pool = same.length ? same : all.filter((v) => v.lang.startsWith(tag.slice(0, 2)));
  const score = (v: SpeechSynthesisVoice) => { const i = NICE.findIndex((rx) => rx.test(v.name)); return (i < 0 ? NICE.length : i) + (/male/i.test(v.name) && !/female/i.test(v.name) ? 2 : 0); };
  return [...pool].sort((a, b) => score(a) - score(b))[0] ?? null;
}

const RUPEES: Record<string, string> = { hi: "रुपये ", gu: "રૂપિયા ", raj: "रिपिया " };
/** Which voice, and what to give it. No browser has a Rajasthani voice; it is written in Devanagari, so the Hindi one reads it. Few browsers have a Gujarati voice. The two scripts are laid out in the same order in
 *  Unicode, so Gujarati can be written in Devanagari letter by letter and read by the Hindi voice. */
export function spoken(text: string, lang: string) {
  const t = text.replace(/₹/g, RUPEES[lang] ?? "rupees ");
  if (lang === "gu") {
    const own = pickVoice("gu-IN");
    if (own) return { say: t, voice: own, tag: "gu-IN" };
    return { say: t.replace(/[\u0A81-\u0AEF]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0x180)), voice: pickVoice("hi-IN"), tag: "hi-IN" };
  }
  const tag = lang === "en" ? "en-IN" : "hi-IN";
  return { say: t, voice: pickVoice(tag), tag };
}
