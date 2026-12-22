// Live call console. Talks to the FastAPI backend; speech uses the browser's Web Speech API (Chrome/Edge).
// Layout follows support-inbox products: callers list · transcript with composer · details pane.
// Element ids (#callBtn, #textIn, #sendBtn, #keys, #transcript, #callerHint, #ttsToggle ...) are used by docs/*.py.
import { Fragment, useEffect, useMemo, useRef, useState } from "react";
import { ArrowRight, ArrowUp, Check, CornerDownLeft, Delete, FileText, Grid3x3, Headphones, MessageCircleQuestion, Mic, Phone, PhoneOff, Search, Square } from "lucide-react";
import { api, Avatar, btn, cx, initials, Kbd, intentName, LANG, Prop, Section, Shell, Status, type Ev, type Tone } from "./ui";
import Ask from "./Ask";
import Tour from "./Tour";
import Vaani, { Sticker, type Mood } from "./Character";
import ChangeCard, { changeFrom, type Change } from "./ChangeCard";
import Receipt, { makeSlip } from "./Receipt";
import { ALL, canListen, Voice, type Heard } from "./voice";
import { GROUPS, habits, PROMPTS, suggest, THINGS, type Lang } from "./prompts";

type Caller = { name: string; mobile: string; cif_last4: string; products: string[] };
type CallState = { language: string; language_asked?: string | null; pace?: number; auth: string; auth_step?: string | null; customer?: string | null; action_stage?: string | null; pending?: string | null; slot?: string | null; offer?: string | null; done?: string[] };
type Cite = { file: string; section: string; mode: string; bm25?: number | null; excerpt?: string; provenance?: string };
type Transfer = { dept: string; summary: { who: string; need: string; done: string[]; why_transferred: string; language: string } };
type Turn = { events: Ev[]; reply: string; lang: string; latency_ms: number; citation?: Cite | null; state: CallState; transfer?: Transfer | null; ended?: boolean };
type Item =
  | { kind: "sys"; text: string }
  | { kind: "msg"; who: "bot" | "caller"; text: string; lang: string; at: string; meta?: string; nlu?: { source: string; confidence: number }; ms?: number; cite?: Cite | null }
  | { kind: "change"; c: Change }
  | { kind: "transfer"; t: Transfer };

const SCENARIOS = GROUPS.flatMap((g) => PROMPTS.filter((p) => p.group === g.id).flatMap((p) =>
  (["en", "hi", "hinglish", "gu", "raj"] as Lang[]).map((l) => ({ g: g.title, label: p.title, lang: LANG[l], say: p.say[l] }))));

/** What the last turn did, in the order it happened. Built only from the events the backend returned. */
type Step = { name: string; value: string; tone: Tone };
/** "Answer to confirmation: yes" -> "Yes"; "...: block_type=permanent" -> "Permanent" */
function answer(label = "") {
  const v = label.startsWith("Answer to") && label.split(": ")[1]?.replace(/^\w+=/, "");
  return v ? (/^\w+$/.test(v) && v !== "unclear" ? v[0].toUpperCase() + v.slice(1) : "Their answer") : "–";
}
function flow(r: Turn): Step[] {
  const ev = r.events, has = (kind: string, status?: string) => ev.find((e) => e.kind === kind && (!status || e.status === status));
  const heard = has("dtmf") ? "Keypad digits" : has("caller") ? LANG[r.lang] || r.lang : "Call started";
  const nlu = ev.filter((e) => e.kind === "nlu").at(-1);
  const understood = has("dtmf") ? "Skipped on purpose" : nlu ? `${intentName(nlu.label)}` : answer(has("dialog")?.label);
  const blocked = has("control", "blocked"), tools = ev.filter((e) => e.kind === "tool"), kb = has("kb", "ok");
  const control: [string, Tone] = blocked ? ["Refused", "bad"] : has("action", "ok") ? ["Done and checked", "ok"] : r.state.auth_step ? ["Held: verify first", "warn"]
    : r.state.pending === "confirm" ? ["Held: needs a yes", "warn"] : has("auth", "ok") ? ["Verified", "ok"] : tools.length ? ["Allowed", "ok"] : ["Nothing to check", "neutral"];
  const source = kb ? kb.detail.file : has("action") ? "Bank: card updated" : tools.length ? `Bank: ${tools.length} lookup${tools.length > 1 ? "s" : ""}` : has("kb") ? "Not in the files" : "None needed";
  return [
    { name: "Heard", value: heard, tone: "neutral" }, { name: "Understood", value: understood, tone: "neutral" }, { name: "Control layer", value: control[0], tone: control[1] },
    { name: "Source", value: source, tone: "neutral" }, { name: r.transfer ? "Transferred" : "Replied", value: `${Math.max(1, Math.round(r.latency_ms))} ms`, tone: r.transfer ? "warn" : "neutral" },
  ];
}

const STATES = ["Call connected", "Caller verified", "Action proposed", "Caller said yes", "Bank made the change", "Change checked"];

const KIND: Record<string, [string, string]> = {
  nlu: ["Understood", "text-brand"], dialog: ["Dialogue", "text-fg-3"], auth: ["Identity", "text-info"], control: ["Control", "text-bad"],
  tool: ["Bank read", "text-ok"], confirm: ["Permission", "text-warn"], action: ["Bank action", "text-ok"], kb: ["Files", "text-info"],
  escalation: ["Transfer", "text-warn"], dtmf: ["Keypad", "text-fg-3"], redaction: ["Masked", "text-bad"], desk: ["Agent", "text-ok"], lang: ["Language", "text-brand"], system: ["Call", "text-fg-3"],
};

const clock = () => new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

function summarise(ev: Ev) {
  const d = ev.detail || {};
  if (ev.kind === "nlu") {
    const parts: string[] = [];
    if (d.source) parts.push(d.source === "llm" ? `via LLM (${d.model})` : "via rules");
    if (d.language) parts.push(`lang ${d.language}`);
    if (d.entities && Object.keys(d.entities).length) parts.push(JSON.stringify(d.entities).replace(/["{}]/g, "").replace(/,/g, ", "));
    if (d.flags?.length) parts.push("flags " + d.flags.join(", "));
    return parts.join(" · ");
  }
  if (ev.kind === "tool") return [d.returned_fields ? d.returned_fields.join(", ") : "", d.latency_ms != null ? `${d.latency_ms} ms` : ""].filter(Boolean).join(" · ");
  if (ev.kind === "kb" && d.file) return `${d.file} › ${d.section} · ${d.mode}${d.bm25 != null ? ` · BM25 ${d.bm25} (next ${d.runner_up ?? "–"})` : ""}`;
  if (ev.kind === "kb") return d.top ? d.top.slice(0, 2).join(" | ") : d.source || "";
  if (ev.kind === "confirm") return [d.token ? `token ${d.token}` : "", d.expires_in_s ? `expires ${d.expires_in_s}s` : "", d.block_type || "", d.changes ? JSON.stringify(d.changes).replace(/["{}]/g, "") : ""].filter(Boolean).join(" · ");
  if (ev.kind === "action") return d.reference ? `ref ${d.reference}` : d.latency_ms != null ? `${d.latency_ms} ms · ${typeof d.result === "object" ? Object.entries(d.result ?? {}).map(([k, v]) => `${k} ${String(v).toLowerCase()}`).join(", ") : d.result || ""}` : "";
  if (ev.kind === "auth") return d.method || d.caller || d.mobile || "";
  return "";
}

function stageIndex(st: CallState | null) {
  if (!st) return -1;
  const s = st.action_stage;
  return s === "proposed" ? 2 : s === "confirmed" ? 3 : s === "executed" ? 4 : s === "verified" ? 5 : st.auth === "verified" ? 1 : 0;
}

/** Loudness history for the waveform, read from the open microphone. */
function useLevels(voice: Voice, on: boolean, bars = 28) {
  const [levels, setLevels] = useState<number[]>([]);
  useEffect(() => {
    if (!on) { setLevels([]); return; }
    const id = setInterval(() => setLevels((l) => [...l.slice(-(bars - 1)), voice.level]), 60);
    return () => clearInterval(id);
  }, [on, voice, bars]);
  return levels;
}
const LISTEN: [string, string][] = [["auto", "Automatic"], ["en-IN", "English"], ["hi-IN", "Hindi"], ["gu-IN", "Gujarati"]];

export default function Simulator() {
  const [health, setHealth] = useState<{ ok: boolean | null; text: string }>({ ok: null, text: "Connecting…" });
  const [callers, setCallers] = useState<Caller[]>([]);
  const [sel, setSel] = useState("0");
  const [callId, setCallId] = useState<string | null>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [events, setEvents] = useState<Ev[]>([]);
  const [st, setSt] = useState<CallState | null>(null);
  const [kp, setKpState] = useState("");
  const [kpOpen, setKpOpen] = useState(false);
  const [text, setText] = useState("");
  const [tts, setTts] = useState(true);
  const [outage, setOutage] = useState(false);
  const [micLang, setMicLang] = useState("auto");
  const [handsFree, setHandsFree] = useState(false);  // microphone open for the whole call
  const greeting = useRef<{ text: string; lang: string } | null>(null);
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [micMsg, setMicMsg] = useState("");
  const [elapsed, setElapsed] = useState(0);
  const [intent, setIntent] = useState("–");
  const [latency, setLatency] = useState("–");
  const [palette, setPalette] = useState(false);
  const [busy, setBusy] = useState(false);
  const [steps, setSteps] = useState<Step[]>([]);
  const [flash, setFlash] = useState<Mood | null>(null);  // a short reaction to what just happened
  const [ringing, setRinging] = useState(false);
  const [ended, setEnded] = useState<{ id: string; at: Date } | null>(null);  // the call that just finished
  const [left, setLeft] = useState<"callers" | "try">("callers");
  const [agent, setAgent] = useState<{ id: string; waited?: number } | null>(null);  // after a transfer: has someone picked up?
  const [tour, setTour] = useState(() => {
    const q = new URLSearchParams(location.search);
    if (q.has("tour")) return q.get("tour") === "1";
    try { return !q.has("say") && !localStorage.getItem("vaani.toured"); } catch { return false; }
  });

  const callRef = useRef<string | null>(null);
  const kpRef = useRef("");
  const ttsRef = useRef(true); ttsRef.current = tts;
  const handsRef = useRef(false);
  const voiceRef = useRef<Voice>(null);
  voiceRef.current ??= new Voice({} as any);
  const voice = voiceRef.current;
  const busyRef = useRef(false);
  const flashTimer = useRef(0);
  // Voice turn latency, measured in the browser: speech recognised (final result) → Vaani's reply audio starts.
  // Includes network + backend + speech-synthesis start-up; excludes the recogniser's own end-of-speech wait.
  const voiceT0 = useRef<number | null>(null);
  const voiceMs = useRef<number[]>([]);
  const transcriptBox = useRef<HTMLDivElement>(null);
  const timelineBox = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const levels = useLevels(voice, handsFree);

  const setKp = (v: string) => { kpRef.current = v; setKpState(v); };
  const caller = sel === "unknown" ? null : callers[+sel];
  const inCall = callId !== null;
  const turns = items.filter((i) => i.kind === "msg" && i.who === "caller").length;
  const blocks = events.filter((e) => e.kind === "control" && e.status === "blocked").length;
  const stage = stageIndex(st);
  const keypadOpen = inCall && (kpOpen || !!st?.auth_step);
  const lastBot = items.map((it, i) => (it.kind === "msg" && it.who === "bot" ? i : -1)).filter((i) => i >= 0).at(-1);

  // ---------------------------------------------------------------- setup
  useEffect(() => {
    api("/api/health")
      .then((h) => { setHealth({ ok: true, text: `Online, ${h.llm ? "rules + LLM" : "rules only"}, ${h.kb_sections} help topics` }); setOutage(h.bank_outage); greeting.current = h.greeting; })
      .catch(() => setHealth({ ok: false, text: "Backend not reachable" }));
    api<Caller[]>("/api/demo/callers").then(setCallers).catch(() => {});
    document.title = "Live call · AU Vaani";
    // Connect the online voice on the first click or key press anywhere, long before she has to speak.
    // Not on the click that starts a call: she speaks right then, and a cancelled warm-up would only be in the way.
    const warm = (e?: Event) => { if (ttsRef.current && !(e?.target as Element | null)?.closest?.("#callBtn, [data-ask]")) voice.warm(); };
    warm();
    addEventListener("pointerdown", warm, true); addEventListener("keydown", warm, true);
    const leave = () => { if (callRef.current) { navigator.sendBeacon(`/api/call/${callRef.current}/end`); callRef.current = null; } };
    const back = (e: PageTransitionEvent) => { if (e.persisted) location.reload(); };  // restored by the Back button: that call is over
    addEventListener("pagehide", leave); addEventListener("pageshow", back);
    return () => { removeEventListener("pagehide", leave); removeEventListener("pageshow", back); removeEventListener("pointerdown", warm, true); removeEventListener("keydown", warm, true); voice.hush(); voice.closeMic(); };
  }, []);

  // Arriving from a question on the home page: start the call and say it.
  const autoRan = useRef(false);
  useEffect(() => {
    const say = new URLSearchParams(location.search).get("say");
    if (!callers.length || !say || autoRan.current) return;
    autoRan.current = true;
    setTimeout(() => history.replaceState(null, "", "/call"), 600);  // so a reload doesn't ask again; after the page fade, which it would cancel
    ask(say);
  }, [callers]);

  // Scroll only the pane itself (scrollIntoView would also scroll the page in the stacked layout).
  const toBottom = (el: HTMLElement | null) => void el?.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  useEffect(() => { if (items.length) toBottom(transcriptBox.current); }, [items]);
  useEffect(() => {  // a finished call shows its receipt from the top (runs after the effect above)
    const box = transcriptBox.current, el = ended && box?.querySelector("#receipt");
    if (box && el) box.scrollTo({ top: box.scrollTop + el.getBoundingClientRect().top - box.getBoundingClientRect().top - 12, behavior: "smooth" });
  }, [ended]);
  useEffect(() => { toBottom(timelineBox.current); }, [events]);

  useEffect(() => {  // a transferred caller sees when an agent takes the call at the desk
    if (!agent || agent.waited != null) return;
    const id = setInterval(() => api<{ call_id: string; waited_s: number | null }[]>("/api/desk").then((list) => {
      const t = list.find((x) => x.call_id === agent.id);
      if (t?.waited_s != null) { setAgent({ id: agent.id, waited: t.waited_s }); if (ttsRef.current) voice.chime("done"); }
    }).catch(() => {}), 1500);
    return () => clearInterval(id);
  }, [agent]);

  useEffect(() => {
    if (!inCall) return;
    inputRef.current?.focus();  // after the render that enables the input
    const t0 = Date.now();
    setElapsed(0);
    const id = setInterval(() => setElapsed(Math.floor((Date.now() - t0) / 1000)), 500);
    return () => clearInterval(id);
  }, [inCall]);

  // ---------------------------------------------------------------- call lifecycle
  /** Say something, starting a call first if there isn't one. */
  async function ask(say: string) {
    if (!callRef.current) await startCall(true);
    await sendText(say);
  }

  /** One request at a time, with a visible wait and a plain explanation if the server can't be reached. Returns false on failure. */
  async function run(work: () => Promise<void>) {
    if (busyRef.current) return false;
    busyRef.current = true; setBusy(true);
    try { await work(); return true; } catch (e) {
      const gone = String(e).includes("Unknown call");
      setItems((x) => [...x, { kind: "sys", text: gone ? "The server restarted, so this call is gone. Start a new one." : "No answer from the server. Check that it is running, then try again." }]);
      if (gone) { voice.closeMic(); setHandsFree(false); callRef.current = null; setCallId(null); }
      return false;
    } finally { busyRef.current = false; setBusy(false); }
  }

  /** A blank page: nothing left of the call before. */
  function clear() {
    setItems([]); setEvents([]); setText(""); setKp(""); setKpOpen(false); setIntent("–"); setLatency("–"); setSt(null); setSteps([]); setEnded(null); setAgent(null); setElapsed(0);
    clearTimeout(flashTimer.current); setFlash(null); voice.pace = 1;
  }

  async function startCall(quiet = false) {
    clear();
    // The greeting is always the same, so it starts with the click. The phone rings until her voice is really there.
    const g = greeting.current, early = !quiet && ttsRef.current && !!g;
    if (early) { voice.ring(); setRinging(true); const t0 = performance.now(); voice.speak(g!.text, g!.lang, () => { voice.stopRing(); setRinging(false); (window as any).vaaniStartMs = Math.round(performance.now() - t0); }, () => { setRinging(false); resume(); }); }
    const opened = await run(async () => {
      const r = await api<Turn & { call_id: string }>("/api/call/start", { caller_number: caller ? caller.mobile : "9000000000" });
      callRef.current = r.call_id; setCallId(r.call_id);
      setItems([{ kind: "sys", text: `Incoming call from ${caller ? "••••••" + caller.mobile.slice(-4) : "an unregistered number"}` }]);
      handle(r, quiet || early);
    });
    if (!opened) { voice.hush(); setRinging(false); }
    // Microphone already allowed on an earlier visit: no need to ask for a click.
    else if (canListen) navigator.permissions?.query({ name: "microphone" as PermissionName }).then((p) => { if (p.state === "granted" && localStorage.getItem("vaani.mic") === "on") void openMic(); }).catch(() => {});
  }

  async function endCall(byVaani = false) {
    const id = callRef.current;
    handsRef.current = false; setHandsFree(false); setListening(false); setRinging(false); voice.closeMic();
    if (id && !byVaani) {  // Vaani's own goodbye is left to finish speaking
      voice.hush();
      clearTimeout(flashTimer.current); setFlash(null);  // whatever she was reacting to is over
      if (ttsRef.current) voice.chime("hangup");
      await api(`/api/call/${id}/end`, {}).catch(() => {});  // hanging up always works for the caller
      setItems((x) => [...x, { kind: "sys", text: "Caller hung up" }]);
    }
    if (id) setEnded({ id, at: new Date() });
    callRef.current = null; setCallId(null);
  }

  async function sendText(t: string) {
    const id = callRef.current;
    if (!id || !t.trim() || busyRef.current) return;
    setText("");
    voice.stopListening(); setListening(false);
    const ok = await run(async () => {
      if (voice.isTalking) await bargeIn();
      handle(await api<Turn>(`/api/call/${id}/say`, { text: t }));
    });
    if (!ok && callRef.current) { setText(t); resume(); }  // give the words back so nothing has to be retyped
  }

  /** One spoken sentence, as written down by each recogniser. The backend keeps the one in the caller's language. */
  async function sendSpeech(all: Heard) {
    const id = callRef.current;
    if (!id) return;
    setText(""); setListening(false);
    voiceT0.current = performance.now();
    const ok = await run(async () => handle(await api<Turn>(`/api/call/${id}/hear`, { alternatives: all })));
    if (!ok) resume();
  }

  async function sendDigits(d: string) {
    const id = callRef.current;
    if (!id || busyRef.current) return;
    voice.hush(); voice.stopListening(); setListening(false);
    setItems((x) => [...x, { kind: "sys", text: `Keypad entry ${"•".repeat(d.length)}` }]);
    await run(async () => handle(await api<Turn>(`/api/call/${id}/keypad`, { digits: d })));
  }

  function keypress(k: string) {
    if (!callRef.current) return;
    if (k === "⌫") setKp(kpRef.current.slice(0, -1));
    else if (k === "Send") { if (kpRef.current) sendDigits(kpRef.current); setKp(""); }
    else if (kpRef.current.length < 12) setKp(kpRef.current + k);
  }

  async function bargeIn() {
    voice.hush();
    const id = callRef.current;
    if (!id) return;
    const r = await api<{ events: Ev[] }>(`/api/call/${id}/barge-in`, {});
    setEvents((x) => [...x, ...r.events]);
  }

  function handle(r: Turn, quiet = false) {
    const newItems: Item[] = [];
    const newEvents: Ev[] = [];
    for (const ev of r.events) {
      if (ev.kind === "caller") newItems.push({ kind: "msg", who: "caller", text: ev.label, lang: ev.detail.lang, at: clock(), meta: ev.detail.redacted ? "digits redacted" : "" });
      else if (ev.kind !== "bot") newEvents.push(ev);
      if (ev.kind === "nlu") setIntent(ev.label.split(" ·")[0]);
    }
    const nlu = r.events.filter((e) => e.kind === "nlu").at(-1);
    newItems.push({ kind: "msg", who: "bot", text: r.reply, lang: r.lang, at: clock(), ms: r.latency_ms, cite: r.citation,
      nlu: nlu ? { source: nlu.detail.source, confidence: Number(nlu.detail.confidence) } : undefined });
    const change = changeFrom(r.events, r.reply);
    if (change) newItems.push({ kind: "change", c: change });
    if (r.transfer) { newItems.push({ kind: "transfer", t: r.transfer }); setAgent({ id: callRef.current! }); }
    if (r.ended) newItems.push({ kind: "sys", text: r.transfer ? "Call transferred" : "Call ended by Vaani" });
    setItems((x) => [...x, ...newItems]);
    setEvents((x) => [...x, ...newEvents]);
    setLatency(`${Math.max(1, Math.round(r.latency_ms))} ms backend`);
    setSt(r.state);
    if (!r.state.auth_step) setKpOpen(false);
    setSteps(flow(r));
    const refused = r.events.some((e) => e.kind === "control" && e.status === "blocked");
    const react: Mood | null = refused ? "refused" : change ? "happy" : r.transfer ? "transfer" : r.events.some((e) => e.kind === "kb" && e.status === "ok") ? "reading" : null;
    if (react) { setFlash(react); clearTimeout(flashTimer.current); flashTimer.current = window.setTimeout(() => setFlash(null), 3600); }
    if (ttsRef.current && (change || refused)) voice.chime(refused ? "refused" : "done");
    langRef.current = r.lang; voice.pace = r.state.pace ?? 1;
    if (!quiet) speak(r.reply, r.lang);
    if (r.ended) endCall(true);
  }

  function demoDigits() {
    const c = caller ?? callers[0];
    return st?.auth_step === "mobile" ? c.mobile : c.cif_last4;
  }
  function fillDemoId() {
    if (callRef.current && callers.length) setKp(demoDigits());
  }
  function closeTour() {
    setTour(false);
    try { localStorage.setItem("vaani.toured", "1"); } catch { /* private mode */ }
  }

  // ---------------------------------------------------------------- speech
  const langRef = useRef("hinglish");
  function speak(reply: string, lang: string) {
    const t0 = voiceT0.current; voiceT0.current = null;
    if (!ttsRef.current) { resume(); return; }
    voice.speak(reply, lang, () => {
      if (t0 == null) return;
      const all = voiceMs.current; all.push(Math.round(performance.now() - t0));
      const p50 = [...all].sort((a, b) => a - b)[Math.floor(all.length / 2)];
      setLatency((l) => `${l} · voice ${all.at(-1)} ms (p50 ${p50}, n ${all.length})`);
    }, resume);
  }

  /** Hands-free: listen again as soon as it is the caller's turn. */
  function resume(fromInterrupt = false) {
    if (!handsRef.current || !callRef.current || busyRef.current || voice.isTalking) return;
    const show = { en: "en-IN", hi: "hi-IN", gu: "gu-IN", raj: "hi-IN" }[langRef.current] ?? "en-IN";
    voice.listen(micLangRef.current === "auto" ? ALL : [micLangRef.current], show, fromInterrupt === true);
    setListening(voice.isListening);
  }
  const micLangRef = useRef(micLang); micLangRef.current = micLang;

  async function openMic() {
    setMicMsg("");
    if (!(await voice.openMic()) || !callRef.current) return;
    handsRef.current = true; setHandsFree(true);
    try { localStorage.setItem("vaani.mic", "on"); } catch { /* private mode */ }
    resume();
  }
  function closeMic() {
    handsRef.current = false; setHandsFree(false); setListening(false); setText("");
    voice.closeMic();
    try { localStorage.setItem("vaani.mic", "off"); } catch { /* private mode */ }
  }
  voice.handlers = {
    onInterim: setText,
    onHeard: sendSpeech,
    onSilence: () => { setListening(false); setText(""); resume(); },
    onInterrupt: () => { void bargeIn(); resume(true); },
    onSpeaking: setSpeaking,
    onProblem: (m) => { setMicMsg(m); handsRef.current = false; setHandsFree(false); setListening(false); },
  };

  // Latest handlers for long-lived callbacks (speech recogniser, document keydown).
  const actions = useRef({ sendText, keypress });
  actions.current = { sendText, keypress };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.defaultPrevented) return;  // already handled (e.g. Enter in the scenario palette)
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setPalette((p) => !p); return; }
      const el = document.activeElement as HTMLElement | null;
      const typing = el?.tagName === "TEXTAREA" || el?.tagName === "SELECT" || (el instanceof HTMLInputElement && el.type === "text");
      if (!callRef.current || typing) return;
      if (/^[0-9]$/.test(e.key)) { setKpOpen(true); actions.current.keypress(e.key); }
      if (e.key === "Backspace") actions.current.keypress("⌫");
      if (e.key === "Enter" && kpRef.current) actions.current.keypress("Send");
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  // ---------------------------------------------------------------- view
  const slip = useMemo(() => ended && items.length ? makeSlip({
    id: ended.id, at: ended.at, events, done: st?.done ?? [], languages: items.flatMap((i) => (i.kind === "msg" && i.who === "caller" ? [i.lang] : [])),
    caller: caller ? "••••••" + caller.mobile.slice(-4) : "an unregistered number", seconds: elapsed, dept: items.flatMap((i) => (i.kind === "transfer" ? [`The ${i.t.dept} team, with a summary`] : []))[0],
  }) : null, [ended, items, events, st, elapsed]);
  const chips = inCall ? suggest(st, (st?.language as Lang) ?? "hinglish", intent.split(" ")[0]) : [];
  const mood: Mood = !inCall && !ringing ? (flash ?? "idle") : ringing ? "ringing" : flash ? flash : busy ? "thinking" : st?.auth_step && !speaking ? "keypad" : speaking ? "speaking" : listening ? "listening" : "idle";
  const hint = mood === "transfer" ? ["Handing you over", "The agent gets a summary, so you don't start again."]
    : !inCall && !ringing ? (slip ? ["Call finished", "Here is your receipt."] : ["Ready when you are", "Pick a question below or press Start call."])
    : ringing ? ["Ringing…", "Vaani is picking up."]
      : mood === "refused" ? ["Not allowed", "The control layer said no. Nothing was shared or changed."] : mood === "happy" ? ["Done and checked", "She read the card back from the bank before saying so."]
        : busy ? ["Thinking…", "Understanding, checking, then answering."]
          : speaking ? ["Vaani is speaking", handsFree ? "Just start talking to interrupt her." : "Turn the microphone on to talk hands-free."]
            : st?.auth_step ? ["Enter the digits on the keypad", "They skip the AI and go straight to the control layer."]
              : listening ? ["Your turn, I'm listening", micLang === "auto" ? "Speak English, हिन्दी, राजस्थानी or ગુજરાતી. No need to choose." : `Listening for ${LISTEN.find(([k]) => k === micLang)![1]} only.`]
                : ["Your turn", handsFree ? "One moment…" : "Type below, or turn the microphone on and just talk."];
  const auth: [Tone, string] = !st ? ["neutral", "Not verified"] : st.auth === "verified" ? ["ok", "Verified"] : st.auth === "locked" ? ["bad", "Locked"] : st.auth_step ? ["warn", "Awaiting keypad"] : ["warn", "Not verified"];
  const mmss = `${String(Math.floor(elapsed / 60)).padStart(2, "0")}:${String(elapsed % 60).padStart(2, "0")}`;

  return (
    <Shell active="/call" title={inCall ? (caller ? caller.name : "Unknown caller") : "Live call"}
      sub={inCall ? "on the line with Vaani" : "You play the caller. Vaani answers."}
      actions={<>
        <button onClick={() => setTour(true)} className={btn.ghost}><MessageCircleQuestion className="size-4" />Show me around</button>
        <span className="hidden 2xl:inline-flex" title={health.text} id="health">
          <Status plain tone={health.ok === null ? "neutral" : health.ok ? "ok" : "bad"}>{health.ok === false ? "Backend offline" : health.text}</Status>
        </span>
        <span className="mx-1 hidden h-4 w-px bg-line 2xl:block" />
        <span id="timer" className={cx("tnum font-mono text-[12px]", inCall ? "text-fg" : "text-fg-3")}>{inCall && <span className="mr-1.5 inline-block size-1.5 animate-pulse rounded-full bg-live align-middle" />}{mmss}</span>
        <button id="callBtn" onClick={() => (inCall ? endCall() : startCall())} disabled={!callers.length} className={inCall ? btn.danger : btn.call}>
          {inCall ? <PhoneOff className="size-3.5" /> : <Phone className="size-3.5" />}<span>{inCall ? "End call" : "Start call"}</span>
        </button>
      </>}>
      <main className="grid min-h-0 flex-1 grid-cols-1 overflow-auto lg:grid-cols-[232px_minmax(0,1fr)_300px] lg:overflow-hidden xl:grid-cols-[256px_minmax(0,1fr)_340px] 2xl:grid-cols-[280px_minmax(0,1fr)_380px]">

        {/* ------------------------------------------------ callers */}
        <aside id="callers" className="order-2 flex flex-col border-t border-line bg-bg lg:order-none lg:min-h-0 lg:border-t-0 lg:border-r">
          <div role="group" aria-label="Left panel" className="flex h-11 shrink-0 items-stretch gap-5 border-b border-line px-4 text-[13.5px]">
            {([["callers", "Who is calling"], ["try", "Things to try"]] as const).map(([k, t]) => (
              <button key={k} aria-pressed={left === k} onClick={() => setLeft(k)}
                className={cx("-mb-px border-b-2 transition-colors", left === k ? "border-brand font-medium text-fg" : "border-transparent text-fg-3 hover:text-fg")}>
                {t}
              </button>
            ))}
          </div>
          {left === "try" && (
            <ul id="things" className="scroll-thin flex-1 overflow-auto px-2 py-2">
              {THINGS.map((m) => {
                const say = m.prompt && PROMPTS.find((p) => p.id === m.prompt)!.say[m.id === "switch" && inCall ? "hi" : "en"];
                return (
                  <li key={m.id}>
                    <button onClick={() => (say ? ask(say) : location.assign("/dashboard"))} className="flex w-full items-center gap-3 rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-muted">
                      <Sticker id={m.id} size={46} />
                      <span><span className={"block text-[13.5px] font-medium text-fg"}>{m.title}</span><span className="block text-[12.5px] leading-snug text-fg-3">{m.hint}</span></span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
          {left === "callers" && <ul className="scroll-thin max-h-[300px] flex-1 overflow-auto px-2 py-2 lg:max-h-none">
            {[...callers.map((c, i) => ({ key: String(i), name: c.name, line: `••••••${c.mobile.slice(-4)} · ${c.products.join(", ")}` })),
              { key: "unknown", name: "Unknown number", line: "9000000000 · not registered" }].map((c) => {
              const on = sel === c.key;
              return (
                <li key={c.key}>
                  <button data-caller={c.key} disabled={inCall && !on} title={inCall && !on ? "End this call first" : undefined} onClick={() => { if (!on) { voice.hush(); clear(); setSel(c.key); } }}
                    className={cx("flex w-full items-center gap-2.5 rounded-md px-2 py-2 text-left transition-colors disabled:opacity-40",
                      on ? "bg-brand-2" : "hover:bg-muted")}>
                    <Avatar label={c.key === "unknown" ? "?" : initials(c.name)} dark={on} />
                    <span className="min-w-0 flex-1">
                      <span className="flex items-center gap-1.5 text-[13px] font-medium text-fg">
                        <span className="truncate">{c.name}</span>
                        {on && inCall && <span className="size-1.5 shrink-0 animate-pulse rounded-full bg-live" />}
                      </span>
                      <span className="block truncate text-[12px] text-fg-3">{c.line}</span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>}
          <div className="border-t border-line bg-brand-2 px-4 py-3">
            <p id="callerHint" className="text-[13px] leading-relaxed text-fg-2">
              {caller ? <>When Vaani asks for the last 4 digits of the Customer ID, enter <b className="tnum font-mono font-medium text-fg">{caller.cif_last4}</b>.</>
                : callers[0] && <>Vaani asks for a registered mobile, e.g. <b className="tnum font-mono font-medium text-fg">{callers[0].mobile}</b>, then Customer ID <b className="tnum font-mono font-medium text-fg">{callers[0].cif_last4}</b>.</>}
            </p>
          </div>
          <div className="space-y-2.5 border-t border-line px-4 py-3 text-[13px] text-fg-2">
            <label className="flex cursor-pointer items-center justify-between gap-3">Read replies aloud
              <input type="checkbox" id="ttsToggle" className="switch" checked={tts} onChange={(e) => setTts(e.target.checked)} /></label>
            <label className="flex cursor-pointer items-center justify-between gap-3">Core-banking outage
              <input type="checkbox" id="outageToggle" className="switch" checked={outage}
                onChange={(e) => { setOutage(e.target.checked); api("/api/admin/outage", { on: e.target.checked }); }} /></label>
            <label className="flex items-center justify-between gap-3">Listen for
              <select id="micLang" value={micLang} onChange={(e) => setMicLang(e.target.value)}
                className="rounded-md border border-line-2 bg-bg px-1.5 py-0.5 text-[12px] text-fg focus:outline-none">
                {LISTEN.map(([k, t]) => <option key={k} value={k}>{t}</option>)}
              </select></label>
          </div>
        </aside>

        {/* ------------------------------------------------ transcript + composer */}
        <section className="flex h-[calc(100dvh-9.5rem)] min-h-[520px] flex-col lg:h-auto lg:min-h-0">
          <ol id="flow" aria-label="How the last reply was made" className="relative grid shrink-0 overflow-hidden grid-cols-5 border-b border-line bg-bg px-2 sm:px-4">
            {(steps.length ? steps : ["Heard", "Understood", "Control layer", "Source", "Replied"].map((name): Step => ({ name, value: "–", tone: "neutral" }))).map((f, i) => (
              <li key={`${i}-${turns}-${events.length}`} title={`${f.name}: ${f.value}`} style={{ animationDelay: `${i * 130}ms` }} className={cx("relative min-w-0 px-2 py-2.5 sm:px-3", steps.length > 0 && "flow-step")}>
                {i > 0 && <ArrowRight aria-hidden className="absolute top-3 -left-2 size-3.5 text-line-2" />}
                <span className="block truncate text-[12px] text-fg-3">{f.name}</span>
                <span key={f.value + turns} className={cx("block truncate text-[13.5px] font-medium",
                  { ok: "text-ok", warn: "text-warn", bad: "text-bad", info: "text-info", live: "text-live", neutral: "text-fg" }[f.tone])}>{f.value}</span>
              </li>
            ))}
            {steps.length > 0 && <i key={events.length} aria-hidden className="flow-spark absolute bottom-0 block h-[3px] w-16 rounded-full bg-ember" />}
          </ol>

          <div className="stage relative flex shrink-0 items-center gap-4 overflow-hidden border-b border-line px-4 py-2 sm:px-6" data-mood={mood} id="stage">
            <Vaani mood={mood} size={104} level={() => voice.level} follow={mood === "idle"} />
            <div className="min-w-0 flex-1" aria-live="polite">
              <p key={hint[0]} className="animate-in font-display text-[21px] leading-tight font-semibold">{hint[0]}</p>
              <p className="text-[13.5px] leading-snug text-fg-2">{hint[1]}</p>
              {handsFree && <span aria-hidden className="mt-1.5 flex h-5 items-center gap-[3px]">{Array.from({ length: 28 }, (_, i) => levels[i - (28 - levels.length)] ?? 0).map((v, i) => <i key={i} className="block w-[3px] rounded-full bg-money transition-[height] duration-75" style={{ height: `${Math.max(14, Math.min(100, v * 130))}%`, opacity: listening ? 1 : 0.35 }} />)}</span>}
            </div>
            {inCall && <button id="talkBtn" onClick={() => (handsFree ? closeMic() : void openMic())} aria-pressed={handsFree}
              className={cx("inline-flex h-11 shrink-0 items-center gap-2 rounded-full px-4 text-[14px] font-medium transition-all active:scale-95 sm:px-5", handsFree ? "bg-money text-white" : "bg-ink text-white hover:bg-ink-2")}>
              <Mic className="size-4" /><span className="hidden sm:inline">{handsFree ? "Hands-free is on" : "Talk hands-free"}</span></button>}
          </div>

          <div ref={transcriptBox} className="scroll-thin min-h-0 flex-1 overflow-x-hidden overflow-y-auto">
            <div id="transcript" className="mx-auto flex max-w-[760px] flex-col px-4 py-5 sm:px-6">
              {items.length === 0 && (
                <div className="py-4">
                  <h2 className="text-[26px] leading-tight font-semibold">What would you like to ask?</h2>
                  <p className="mt-1.5 mb-5 text-[14.5px] text-fg-2">Pick a question and the call starts for you, as {caller ? caller.name : "an unknown number"}. Or press Start call and say it yourself.</p>
                  <Ask compact onAsk={ask} />
                </div>
              )}
              {items.map((it, i) => <TranscriptItem key={i} it={it} caller={caller} speaking={speaking && i === lastBot} waited={agent ? agent.waited : undefined} />)}
              {busy && items.length > 0 && <div className="thinking flex items-center gap-3 py-2.5" role="status"><Vaani mood="thinking" size={34} /><span className="flex gap-1"><i /><i /><i /></span><span className="sr-only">Vaani is replying</span></div>}
              {!inCall && slip && <Receipt slip={slip} onAgain={clear} />}
            </div>
          </div>

          {/* composer */}
          <div id="composer" className="shrink-0 px-4 pb-3">
            {inCall && chips.length > 0 && (
              <div id="suggestions" className="mx-auto mb-2.5 flex max-w-[760px] flex-wrap items-center gap-1.5">
                <span className="mr-1 text-[12.5px] text-fg-3">{st?.auth_step ? "Vaani needs digits" : st?.pending === "confirm" || st?.pending === "slot" ? "She's waiting for" : "You could say"}</span>
                {chips.map((c) => (
                  <button key={c.text} onClick={() => (c.digits ? sendDigits(demoDigits()) : sendText(c.text))}
                    className="animate-in rounded-full bg-brand-2 px-3 py-1.5 text-[13.5px] text-brand transition-colors hover:bg-brand hover:text-white">{c.text}</button>
                ))}
                <span id="habits" className="ml-auto flex gap-0.5">{habits((st?.language as Lang) ?? "hinglish").map((t) => <button key={t} onClick={() => sendText(t)} className="rounded-full px-2.5 py-1.5 text-[13px] text-fg-2 underline decoration-line-2 underline-offset-4 transition-colors hover:text-fg hover:decoration-fg-3">{t}</button>)}</span>
              </div>
            )}
            <div className="mx-auto max-w-[760px] overflow-hidden rounded-xl border border-line-2 bg-bg shadow-[0_1px_2px_rgba(0,0,0,0.04)] transition-shadow focus-within:border-brand focus-within:shadow-[0_0_0_3px_rgba(91,42,156,0.12)]">
              {/* keypad strip */}
              <div className="reveal" data-open={keypadOpen}>
                <div>
                  <div id="keypadBox" className="border-b border-line bg-subtle px-3 py-2.5">
                    <div className="mb-2 flex items-center gap-2 text-[12px]">
                      <span className="font-medium text-fg">Keypad</span>
                      <span className="truncate text-fg-3">Digits go to the control layer only, never the model or transcript.</span>
                      {st?.auth_step && <span className="shrink-0 text-warn">Vaani is asking</span>}
                      <button id="fillHint" onClick={fillDemoId} disabled={!inCall} className="ml-auto shrink-0 font-medium text-fg-2 underline decoration-line-2 underline-offset-2 hover:text-fg">Use demo ID</button>
                    </div>
                    <div className="flex items-center gap-2">
                      <div id="kpDisplay" className="tnum flex h-8 w-28 shrink-0 items-center rounded-md border border-line-2 bg-bg px-2.5 font-mono text-[15px] tracking-[0.3em] text-fg">
                        {kp ? "•".repeat(kp.length) : <span className="text-[12px] tracking-normal text-fg-3">digits</span>}
                      </div>
                      <div id="keys" className="grid flex-1 grid-cols-12 gap-1">
                        {["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "⌫", "Send"].map((k) => (
                          <button key={k} type="button" data-k={k} disabled={!inCall} onClick={() => keypress(k)}
                            onMouseDown={(e) => e.preventDefault() /* keys never take focus, so Enter can't re-press one */}
                            className={cx("flex h-8 items-center justify-center rounded-md text-[13px] transition-colors disabled:opacity-40",
                              k === "Send" ? "bg-brand font-medium text-white hover:bg-brand/85" : "border border-line-2 bg-bg font-mono text-fg hover:bg-muted active:bg-line")}>
                            {k === "⌫" ? <Delete className="size-3.5" /> : k}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <form onSubmit={(e) => { e.preventDefault(); if (!text.trim() && kpRef.current) keypress("Send"); else sendText(text); }}>
                <div className="relative">
                  <input id="textIn" ref={inputRef} value={text} onChange={(e) => setText(e.target.value)} disabled={!inCall} autoComplete="off"
                    placeholder={!inCall ? "Start a call to talk to Vaani" : listening ? "" : "Say something as the caller…"}
                    className="h-12 w-full bg-transparent px-4 text-[14px] placeholder:text-fg-3 focus:outline-none disabled:cursor-not-allowed" />
                  {listening && !text && (
                    <div className="pointer-events-none absolute inset-y-0 left-4 flex items-center gap-3 text-[13px] text-fg-3">
                      <span className="flex h-5 items-center gap-[2px]">
                        {Array.from({ length: 28 }, (_, i) => levels[i - (28 - levels.length)] ?? 0).map((v, i) => (
                          <i key={i} className="block w-[2px] rounded-full bg-live transition-[height] duration-75" style={{ height: `${Math.max(10, v * 100)}%` }} />
                        ))}
                      </span>
                      {micLang === "auto" ? "Listening. Speak English, Hindi, Rajasthani or Gujarati" : `Listening in ${LISTEN.find(([k]) => k === micLang)![1]}`}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-1 px-2 pb-2">
                  <button type="button" onClick={() => setPalette(true)} className={btn.ghost}><Search className="size-3.5" />All questions<span className="ml-1 hidden sm:inline-flex"><Kbd>Ctrl K</Kbd></span></button>
                  <button type="button" onClick={() => setKpOpen((o) => !o)} disabled={!inCall} className={cx(btn.ghost, keypadOpen && "bg-muted text-fg")}><Grid3x3 className="size-3.5" />Keypad</button>
                  {micMsg && <span className="ml-2 truncate text-[12px] text-bad">{micMsg}</span>}
                  <div className="ml-auto flex items-center gap-1.5">
                    <button id="micBtn" type="button" disabled={!inCall} onClick={() => (handsFree ? closeMic() : void openMic())} aria-pressed={handsFree} aria-label={handsFree ? "Turn the microphone off" : "Talk to Vaani"}
                      className={cx("grid size-8 place-items-center rounded-full transition-colors disabled:opacity-40",
                        handsFree ? "bg-live text-white" : "border border-line-2 text-fg hover:bg-muted")}>
                      {handsFree ? <Square className="size-3 fill-current" /> : <Mic className="size-4" strokeWidth={1.8} />}
                    </button>
                    <button id="sendBtn" type="submit" disabled={!inCall} aria-label="Send"
                      className="grid size-8 place-items-center rounded-full bg-brand text-white transition-colors hover:bg-brand/85 disabled:bg-line-2"><ArrowUp className="size-4" strokeWidth={2} /></button>
                  </div>
                </div>
              </form>
            </div>
            <p className="mx-auto mt-2 max-w-[760px] text-center text-[11.5px] text-fg-3">
              Synthetic data. Vaani acts only after keypad verification and an explicit yes.
            </p>
          </div>
        </section>

        {/* ------------------------------------------------ details */}
        <aside id="details" className="scroll-thin order-3 flex flex-col lg:order-none lg:min-h-0 lg:overflow-auto bg-bg border-t border-line lg:border-t-0 lg:border-l">
          <Section title="Steps before an action" aside={<Status tone="ok">Enforced</Status>}>
            <ol id="states" className="space-y-0.5">
              {STATES.map((label, i) => {
                const done = i <= stage && stage >= 0;
                const current = i === stage;
                return (
                  <li key={label} className={cx("relative flex h-7 items-center gap-2.5 text-[13px] transition-colors duration-300", done ? "text-fg" : "text-fg-3")}>
                    {i > 0 && <span aria-hidden className={cx("absolute -top-1.5 left-[7.5px] h-3 w-px transition-colors duration-300", done ? "bg-brand" : "bg-line-2")} />}
                    <span className={cx("grid size-4 place-items-center rounded-full transition-all duration-300",
                      done ? (i === 5 ? "bg-ok text-white" : "bg-brand text-white") : "border border-line-2")}>
                      {done && <Check className="size-2.5" strokeWidth={3.5} />}
                    </span>
                    {label}
                    {current && <span className="ml-auto text-[12px] text-fg-3">current</span>}
                  </li>
                );
              })}
            </ol>
          </Section>

          <Section title="Call">
            <Prop label="Caller" id="factCaller">{st?.customer ? `${st.customer}` : st?.auth_step ? "Verifying…" : "Not verified"}</Prop>
            <Prop label="Identity"><Status tone={auth[0]} id="authPill">{auth[1]}</Status></Prop>
            <Prop label="Language" id="langPill">{st ? `${LANG[st.language] || st.language}${st.language_asked ? ", as asked" : ""}` : "–"}</Prop>
            {st?.pace != null && st.pace !== 1 && <Prop label="Speed" id="factPace">{Math.round(st.pace * 100)}%, as asked</Prop>}
            <Prop label="Intent" id="factIntent">{intent === "–" ? intent : intentName(intent)}</Prop>
            <Prop label="Latency" id="factLatency" mono>{latency}</Prop>
            <Prop label="Blocked" id="factBlocks" mono><span className={blocks ? "text-bad" : ""}>{blocks}</span></Prop>
          </Section>

          <div className="flex min-h-[280px] flex-1 flex-col">
            <div className="flex h-11 shrink-0 items-center px-4 text-[13px]">
              <span className="font-medium">Events</span>
              <span className="tnum ml-2 text-fg-3">{events.length}</span>
            </div>
            <div ref={timelineBox} className="scroll-thin min-h-0 flex-1 overflow-auto pb-3">
              <ul id="timeline">
                {events.length === 0 && <li className="px-4 py-6 text-[13px] text-fg-3">Every decision, bank call, confirmation and block is listed here.</li>}
                {events.map((ev, i) => <EventRow key={i} ev={ev} />)}
              </ul>
            </div>
          </div>
        </aside>
      </main>

      <Palette open={palette} onClose={() => setPalette(false)} onPick={(say) => { setPalette(false); ask(say); }} />
      {tour && callers.length > 0 && <Tour onClose={closeTour} />}
    </Shell>
  );
}

function EventRow({ ev }: { ev: Ev }) {
  const [abbr, color] = KIND[ev.kind] || ["•", "text-fg-3"];
  const detail = summarise(ev);
  const blocked = ev.status === "blocked";
  return (
    <li className={cx("ev grid animate-in grid-cols-[34px_72px_1fr] gap-2 border-l-2 py-1.5 pr-4 pl-[14px] text-[12.5px] transition-colors hover:bg-subtle", ev.status,
      blocked ? "border-bad bg-bad/[0.04]" : "border-transparent")}>
      <time className="tnum pt-px font-mono text-[11px] text-fg-3">{(ev.t_ms / 1000).toFixed(1)}s</time>
      <span className={cx("text-[12px] leading-snug font-medium", color)}>{abbr}</span>
      <div className="min-w-0">
        <p className={cx("leading-snug", blocked ? "font-medium text-bad" : "text-fg")}>
          {ev.kind === "action" && ev.status === "ok" && <Check className="mr-1 inline size-3 -translate-y-px text-ok" strokeWidth={3} />}
          {blocked && "Blocked: "}{ev.kind === "nlu" && ev.detail?.confidence != null ? `${intentName(ev.label)}, ${Math.round(ev.detail.confidence * 100)}% sure` : ev.label}
        </p>
        {detail && <p className="mt-0.5 font-mono text-[11px] leading-snug break-words text-fg-3">{detail}</p>}
      </div>
    </li>
  );
}

function TranscriptItem({ it, caller, speaking, waited }: { it: Item; caller: Caller | null; speaking: boolean; waited?: number }) {
  if (it.kind === "sys") {
    return <div className="sysline my-3 flex animate-in items-center gap-3 text-[12px] text-fg-3"><span className="h-px flex-1 bg-line" />{it.text}<span className="h-px flex-1 bg-line" /></div>;
  }
  if (it.kind === "change") return <ChangeCard c={it.c} />;
  if (it.kind === "transfer") {
    const s = it.t.summary;
    return (
      <div className="transfer-card my-3 ml-10 animate-in rounded-lg border border-line-2">
        <div className="flex items-center gap-2 border-b border-line px-4 py-2.5 text-[13px] font-medium"><Headphones className="size-3.5 text-warn" />Warm transfer to the {it.t.dept} team</div>
        <dl className="grid grid-cols-[104px_1fr] gap-x-3 gap-y-1.5 px-4 py-3 text-[13px]">
          <dt className="text-fg-3">Who</dt><dd>{s.who}</dd>
          <dt className="text-fg-3">Needs</dt><dd>{s.need}</dd>
          <dt className="text-fg-3">Already done</dt><dd>{s.done.map((d) => <div key={d}>{d}</div>)}</dd>
          <dt className="text-fg-3">Why</dt><dd>{s.why_transferred}</dd>
          <dt className="text-fg-3">Language</dt><dd>{LANG[s.language] || s.language}</dd>
        </dl>
        <p id="agent" role="status" className={cx("flex flex-wrap items-center gap-x-2 border-t border-line px-4 py-2.5 text-[13.5px] transition-colors", waited != null && "bg-money-2 font-medium text-money")}>
          {waited != null ? <><Check className="size-4" strokeWidth={3} />An agent picked up after {Math.round(waited)} s, with this summary on screen.</>
            : <><span className="size-2 animate-pulse rounded-full bg-live" />Waiting for an agent.<a href="/desk" target="_blank" className="font-medium text-brand hover:underline">Open the agent desk</a></>}
        </p>
      </div>
    );
  }
  const bot = it.who === "bot";
  const meta = [LANG[it.lang] || it.lang, it.nlu ? `${it.nlu.source === "llm" ? "LLM" : "rules"} ${Math.round(it.nlu.confidence * 100)}%` : "", it.ms != null ? `${Math.max(1, Math.round(it.ms))} ms` : "", it.meta || ""].filter(Boolean);
  return (
    <div className={cx("msg group flex bubble-in gap-3 rounded-lg py-2.5", it.who)}>
      {bot ? <span className="grid size-7 shrink-0 place-items-center overflow-visible"><Vaani mood={speaking ? "speaking" : "idle"} size={34} /></span> : <Avatar label={caller ? initials(caller.name) : "?"} />}
      <div className="min-w-0 flex-1">
        <div className="who flex items-baseline gap-2 text-[12px]">
          <span className="text-[13px] font-medium text-fg">{bot ? "Vaani" : caller?.name ?? "Caller"}</span>
          <span className="tnum text-fg-3">{it.at}</span>
          {speaking && <span className="flex h-2.5 items-end gap-[2px] self-center">{[0, 1, 2].map((i) => <i key={i} className="block w-[2px] animate-pulse rounded-full bg-fg-3" style={{ height: `${50 + i * 25}%`, animationDelay: `${i * 0.15}s` }} />)}</span>}
          <span className="meta ml-auto truncate font-mono text-[11px] text-fg-3"
            title={it.nlu ? `understood via ${it.nlu.source === "llm" ? "LLM" : "rules"} · confidence ${it.nlu.confidence.toFixed(2)}` : undefined}>
            {meta.map((m, i) => <Fragment key={i}>{i > 0 && " · "}{m}</Fragment>)}
          </span>
        </div>
        <p className={cx("mt-0.5 text-[14px] leading-[1.6]", bot ? "text-fg" : "text-fg-2")}>{it.text}</p>
        {it.cite && (
          <div className="cite mt-2 inline-flex max-w-full items-center gap-2 rounded-md border border-line px-2.5 py-1.5 text-[12px]" title={it.cite.excerpt || it.cite.provenance || ""}>
            <FileText className="size-3.5 shrink-0 text-fg-3" />
            <span className="truncate"><span className="font-medium text-fg">{it.cite.file}</span><span className="text-fg-3"> › {it.cite.section}</span></span>
            <span className="shrink-0 text-fg-3">· {it.cite.mode}{it.cite.bm25 != null ? ` · match ${it.cite.bm25}` : ""}</span>
          </div>
        )}
      </div>
    </div>
  );
}

/** Search every question, in every language (Ctrl/⌘ K). Starts a call if there isn't one. */
function Palette({ open, onClose, onPick }: { open: boolean; onClose: () => void; onPick: (say: string) => void }) {
  const [q, setQ] = useState("");
  const [idx, setIdx] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const flat = useMemo(() => SCENARIOS.filter((s) => `${s.label} ${s.say} ${s.lang} ${s.g}`.toLowerCase().includes(q.toLowerCase())), [q]);
  useEffect(() => { if (open) { setQ(""); setIdx(0); setTimeout(() => inputRef.current?.focus(), 0); } }, [open]);
  useEffect(() => setIdx(0), [q]);
  if (!open) return null;
  const pick = (i: number) => { if (flat[i]) onPick(flat[i].say); };
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-fg/10 pt-[14vh]" onMouseDown={onClose}>
      <div className="w-[640px] max-w-[92vw] animate-pop overflow-hidden rounded-xl bg-bg shadow-pop" onMouseDown={(e) => e.stopPropagation()}
        onKeyDown={(e) => {
          if (e.key === "Escape") onClose();
          if (e.key === "ArrowDown") { e.preventDefault(); setIdx((i) => Math.min(flat.length - 1, i + 1)); }
          if (e.key === "ArrowUp") { e.preventDefault(); setIdx((i) => Math.max(0, i - 1)); }
          if (e.key === "Enter") { e.preventDefault(); pick(idx); }
        }}>
        <div className="flex items-center gap-2.5 border-b border-line px-4">
          <Search className="size-4 text-fg-3" />
          <input ref={inputRef} value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search questions" placeholder="Search questions, for example EMI or हिन्दी" className="h-12 flex-1 bg-transparent text-[14px] placeholder:text-fg-3 focus:outline-none" />
          <Kbd>Esc</Kbd>
        </div>
        <div id="scenarios" className="scroll-thin max-h-[52vh] overflow-auto p-1.5">
          {flat.length === 0 && <p className="px-3 py-6 text-center text-[13px] text-fg-3">No question matches. Type it in the message box instead.</p>}
          {flat.map((s, i) => (
            <Fragment key={s.say}>
              {(i === 0 || flat[i - 1].g !== s.g) && <p className="px-2.5 pt-2.5 pb-1 text-[11.5px] text-fg-3">{s.g}</p>}
              <button onMouseEnter={() => setIdx(i)} onClick={() => pick(i)}
                className={cx("chip flex w-full items-center gap-3 rounded-md px-2.5 py-2 text-left", i === idx ? "bg-muted" : "")}>
                <span className="min-w-0 flex-1 truncate text-[14px] text-fg">{s.say}</span>
                <span className="shrink-0 text-[12.5px] text-fg-3">{s.label}, {s.lang}</span>
                {i === idx && <CornerDownLeft className="size-3.5 shrink-0 text-fg-3" />}
              </button>
            </Fragment>
          ))}
        </div>
      </div>
    </div>
  );
}
