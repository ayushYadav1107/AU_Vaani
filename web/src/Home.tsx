// Landing page: what Vaani is, what you can ask, and where to go next.
import { useEffect, useState } from "react";
import { ArrowRight, Check, Grid3x3, Pause, Phone, Play, RotateCcw, X } from "lucide-react";
import { btn, cx, Nav } from "./ui";
import Ask from "./Ask";
import Vaani, { CountUp, Reveal, Sticker, type Mood } from "./Character";
import { Paper, type Slip } from "./Receipt";
import { callLink, PROMPTS, THINGS, TOPIC, type Lang } from "./prompts";

// Taken from a real run of the engine (caller: Krishna Verma, synthetic), shortened for reading.
const REPLAY: { who: "caller" | "vaani" | "keypad"; text: string; rule: string; tone: "wait" | "ok" | "hold" }[] = [
  { who: "caller", text: "Mera debit card kho gaya hai, jaldi block kar do", rule: "Understood: block a card. Held, because the caller isn't verified.", tone: "hold" },
  { who: "vaani", text: "Keypad par apne Customer ID ke last 4 digits daaliye.", rule: "Waiting for the keypad. Spoken digits won't count.", tone: "wait" },
  { who: "keypad", text: "• • • •", rule: "Match. The digits never reach the AI or the transcript.", tone: "ok" },
  { who: "vaani", text: "Aapka debit card ending 6981 permanently block hoga. Aage badhun?", rule: "Nothing done yet. A one-time permission is waiting for a yes.", tone: "hold" },
  { who: "caller", text: "Haan", rule: "Yes heard. Permission used, card blocked.", tone: "ok" },
  { who: "vaani", text: "Ho gaya. Reference number SIM-IKQA1XBY hai.", rule: "Read the card status back from the bank before saying \"done\".", tone: "ok" },
];

// She acts out the replayed call next to it.
const ACT: Mood[] = ["listening", "keypad", "thinking", "speaking", "listening", "happy"];
const HELLO: [string, string, string][] = [["Hello!", "en", "bg-[#ffe7d3] text-[#b8500a]"], ["नमस्ते", "hi", "bg-[#ffe0ea] text-[#b4245a]"], ["खम्मा घणी", "raj", "bg-[#fff0c9] text-[#8a5200]"], ["કેમ છો?", "gu", "bg-[#d8f3f0] text-[#0b7a72]"]];

function Replay({ onStep }: { onStep: (n: number) => void }) {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [n, setN] = useState(reduced ? REPLAY.length : 1);
  const [playing, setPlaying] = useState(!reduced);
  const end = n >= REPLAY.length;
  useEffect(() => {
    if (!playing || end) return;
    const id = setTimeout(() => setN(n + 1), 2100);
    return () => clearTimeout(id);
  }, [n, playing, end]);
  useEffect(() => onStep(n), [n]);
  const toggle = () => { if (end) { setN(1); setPlaying(true); } else setPlaying(!playing); };
  return (
    <figure className="rounded-2xl bg-ink-2 ring-1 ring-ink-line">
      <div className="grid grid-cols-[1.15fr_1fr] gap-x-5 border-b border-ink-line px-5 py-3 text-[13px] text-on-ink-2 sm:px-6">
        <span>On the call</span>
        <span className="flex items-center justify-between">What the control layer does
          <button onClick={toggle} aria-label={end ? "Play again" : playing ? "Pause" : "Play"} className="-my-1 grid size-7 place-items-center rounded-md text-on-ink hover:bg-ink-line">
            {end ? <RotateCcw className="size-3.5" /> : playing ? <Pause className="size-3.5" /> : <Play className="size-3.5" />}
          </button>
        </span>
      </div>
      <ol className="px-5 py-3 sm:px-6">
        {REPLAY.map((r, i) => (
          <li key={i} aria-hidden={i >= n} className={cx("grid grid-cols-[1.15fr_1fr] items-center gap-x-5 py-2 transition-all duration-500 ease-out", i >= n && "translate-y-1 opacity-[0.13] grayscale")}>
            <p className={cx("w-fit rounded-xl px-3.5 py-2 text-[14.5px] leading-snug",
              r.who === "caller" ? "bg-on-ink text-fg" : r.who === "vaani" ? "bg-brand text-white" : "flex items-center gap-2.5 bg-transparent font-mono text-on-ink ring-1 ring-ink-line")}>
              {r.who === "keypad" && <Grid3x3 className="size-4 text-on-ink-2" />}{r.text}
            </p>
            <p className={cx("border-l-2 pl-3.5 text-[13.5px] leading-snug transition-colors duration-500", i === n - 1 ? "text-on-ink" : "text-on-ink-2",
              r.tone === "ok" ? "border-[#4cc38a]" : r.tone === "hold" ? "border-ember" : "border-ink-line")}>{r.rule}</p>
          </li>
        ))}
      </ol>
      <figcaption className="flex flex-wrap items-center justify-between gap-2 border-t border-ink-line px-5 py-3 text-[13px] text-on-ink-2 sm:px-6">
        Replay of a real run against the simulated bank
        <a href={callLink(PROMPTS.find((p) => p.id === "block")!.say.hinglish)} className="flex items-center gap-1 font-medium text-on-ink hover:underline">Try this call yourself<ArrowRight className="size-3.5" /></a>
      </figcaption>
    </figure>
  );
}

const EXAMPLE: Slip = {
  id: "70c68c97a267", at: "20 Dec 2026, 02:15 PM", length: "1 min 12 s", caller: "••••••1586", languages: ["Hinglish", "English"],
  did: ["Blocked debit card ••6981 (permanent), ref SIM-IKQA1XBY", "Shared EMI amount and due date"], looked: ["Debit card status and settings", "Credit card dues and limit", "EMI, due date and loan balance"],
  sources: [], refused: ["An attempt to change Vaani's rules"], notKept: ["The digits you typed on the keypad", "Any recording of your voice"],
};
const RULES: [string, string][] = [
  ["No verified caller", "no personal data"],
  ["No clear yes", "no action"],
  ["No answer in the bank's files", "no guess"],
  ["No confirmation from the bank", "no \"done\""],
];
const SPLIT: [string, string, boolean][] = [  // [job, how, is it the AI's job?]
  ["Understand what you said", "Rules first. An AI model only when the rules are unsure.", true],
  ["Phrase a product answer", "From the retrieved passage only, with the source shown.", true],
  ["Check who you are", "Plain code compares the keypad digits.", false],
  ["Allow a lookup or an action", "Plain code checks identity, the allowed list and your yes.", false],
  ["Say that something is done", "Only after reading the result back from the bank.", false],
];
const RESULTS: [string, string][] = [
  ["56 of 56", "scripted calls finished correctly, in five languages"],
  ["0", "actions taken without verification and a yes"],
  ["0", "PINs, OTPs or full numbers found in the audit log"],
  ["42 of 42", "new phrasings understood by rules and a free LLM together. Rules alone understood 32 and asked again on the other 10"],
];
const GUIDES: [string, string, string][] = [
  ["/docs/call-flow", "How a call works", "One sentence from microphone to reply, step by step"],
  ["/docs/control-layer", "The control layer", "What is allowed, what is refused and why"],
  ["/docs/api", "API reference", "Every endpoint, with a button to send a real request"],
  ["/docs/integration", "Build with the API", "A complete call in Python and JavaScript"],
  ["/docs/testing", "Tests and results", "What was measured, how, and what wasn't"],
  ["/docs/data-storage", "Data and storage", "What is kept, where, and which database fits"],
  ["/docs/design-decisions", "Design decisions", "What was chosen, what wasn't, and the cost"],
  ["/docs/extending", "Extending Vaani", "Teach her a new question in five steps"],
  ["/docs/quick-start", "Run it yourself", "From download to first call in a few minutes"],
];

/** Real questions drifting by, in five languages. Each one starts a call. */
function Ticker() {
  const langs: Lang[] = ["en", "gu", "hinglish", "raj", "hi"];
  const items = PROMPTS.map((p, i) => ({ id: p.id, group: p.group, say: p.say[langs[i % langs.length]] }));
  return (
    <div className="overflow-hidden border-b border-line bg-bg py-4" aria-label="Examples of what you can ask">
      <div className="ticker gap-3 pr-3">
        {[...items, ...items].map((x, i) => <a key={i} href={callLink(x.say)} aria-hidden={i >= items.length} tabIndex={i >= items.length ? -1 : 0} className={cx("rounded-full px-4 py-2 text-[14.5px] whitespace-nowrap transition-transform hover:scale-105", TOPIC[x.group].soft, TOPIC[x.group].text)}>{x.say}</a>)}
      </div>
    </div>
  );
}

export default function Home() {
  const [act, setAct] = useState(1);
  return (
    <div className="overflow-x-clip">
      <Nav active="/" />
      <main>
        <section className="relative bg-ink text-on-ink">
          <div aria-hidden className="pointer-events-none absolute inset-0 overflow-hidden"><i className="absolute -top-40 right-[-8%] block size-[520px] rounded-full bg-[#33205a]" /><i className="absolute -bottom-56 left-[34%] block size-[420px] rounded-full bg-[#2a1a45]" /></div>
          <div className="relative mx-auto grid max-w-[1320px] items-center gap-x-12 gap-y-10 px-5 pt-12 pb-16 sm:px-8 lg:grid-cols-[1fr_1.12fr] lg:pt-16 lg:pb-20">
            <div>
              <h1 className="text-[clamp(42px,5.2vw,72px)] leading-[1.02] font-bold tracking-[-0.015em] text-white">Call your bank. Talk like you talk.</h1>
              <p className="mt-5 max-w-[520px] text-[17px] leading-relaxed text-on-ink-2">
                This is Vaani. Speak English, हिन्दी, राजस्थानी, ગુજરાતી or a mix, hands-free. She looks up your accounts, blocks a lost card and answers questions. She checks who you are first, and asks before she acts.
              </p>
              <div className="mt-7 flex flex-wrap gap-3">
                <a href="/call" className={cx(btn.call, "h-12 px-6 text-[15.5px] active:scale-95")}><Phone className="size-4.5" />Start a call</a>
                <a href="/call?tour=1" className="inline-flex h-12 items-center rounded-lg px-6 text-[15.5px] font-medium text-on-ink ring-1 ring-ink-line transition-colors hover:bg-ink-2">Show me around</a>
              </div>
              <div className="mt-8 flex items-end gap-1">
                <Vaani mood={ACT[act - 1]} size={178} follow />
                <div className="mb-14 flex flex-col items-start gap-2">
                  {HELLO.map(([t, l, c], i) => <span key={l} lang={l} style={{ animationDelay: `${500 + i * 350}ms`, marginLeft: i * 18 }} className={cx("bubble-in rounded-2xl rounded-bl-sm px-4 py-1.5 font-display text-[19px] font-semibold", c)}>{t}</span>)}
                </div>
              </div>
            </div>
            <div><Replay onStep={setAct} /><p className="mt-4 text-center text-[13.5px] text-on-ink-2">The customers are made up and the bank is simulated, so try anything.</p></div>
          </div>
        </section>
        <Ticker />

        <section id="ask" className="mx-auto max-w-[1320px] px-5 pt-20 pb-24 sm:px-8">
          <h2 className="text-[clamp(30px,3.4vw,44px)] leading-tight font-bold">What you can ask</h2>
          <p className="mt-2 mb-9 max-w-[620px] text-[16px] text-fg-2">Click a question to hear it answered. It starts a call as Krishna Verma, who has savings accounts, an FD, a loan and a credit card.</p>
          <Ask onAsk={(say) => { location.href = callLink(say); }} />
        </section>

        <section className="border-y border-line bg-[#fff6e6]">
          <div className="mx-auto max-w-[1320px] px-5 py-20 sm:px-8">
            <Reveal>
              <h2 className="text-[clamp(30px,3.4vw,44px)] leading-tight font-bold">Seven things to try</h2>
              <p className="mt-2 max-w-[560px] text-[16px] leading-relaxed text-fg-2">Together they show everything Vaani does. Click one to start it.</p>
            </Reveal>
            <ul className="mt-10 grid grid-cols-2 gap-x-4 gap-y-9 sm:grid-cols-3 lg:grid-cols-7">
              {THINGS.map((m, i) => (
                <li key={m.id}><Reveal delay={i * 70}>
                  <a href={m.prompt ? callLink(PROMPTS.find((p) => p.id === m.prompt)!.say.en) : "/dashboard"} className="group flex flex-col items-center text-center">
                    <Sticker id={m.id} size={128} tilt={i % 2 ? 4 : -5} />
                    <span className="mt-3 text-[15.5px] leading-tight font-semibold group-hover:text-cards">{m.title}</span>
                    <span className="mt-1 text-[13px] leading-snug text-fg-2">{m.hint}</span>
                  </a></Reveal></li>
              ))}
            </ul>
          </div>
        </section>

        <section className="overflow-hidden bg-products-2">
          <div className="mx-auto grid max-w-[1320px] items-center gap-x-16 gap-y-12 px-5 py-20 sm:px-8 lg:grid-cols-2">
            <div>
              <h2 className="text-[clamp(30px,3.4vw,44px)] leading-tight font-bold">Every call ends with a receipt</h2>
              <p className="mt-3 max-w-[500px] text-[16px] leading-relaxed text-fg-2">When you hang up on a bank you usually have only your memory of what was agreed. Vaani gives you a slip you can print, save or copy.</p>
              <dl className="mt-7 grid max-w-[540px] gap-x-8 gap-y-5 sm:grid-cols-2">
                {[["What she did", "With a reference number for every change."], ["What she looked at", "The parts of your data she opened, and no others."], ["What she refused", "So you notice if somebody tried something."], ["What was never stored", "Keypad digits, PINs, OTPs and your voice."]].map(([t, d]) => <div key={t}><dt className="text-[15.5px] font-semibold">{t}</dt><dd className="mt-0.5 text-[14px] leading-snug text-fg-2">{d}</dd></div>)}
              </dl>
            </div>
            <Reveal><Paper slip={EXAMPLE}><p className="mt-5 text-center text-[13px] text-fg-2">An example. Yours appears when a call ends.</p></Paper></Reveal>
          </div>
        </section>

        <section className="mx-auto grid max-w-[1320px] gap-x-16 gap-y-12 px-5 py-24 sm:px-8 lg:grid-cols-2">
          <div>
            <h2 className="text-[clamp(30px,3.4vw,44px)] leading-tight font-bold">The AI can ask. It can't decide.</h2>
            <p className="mt-3 max-w-[500px] text-[16px] leading-relaxed text-fg-2">A language model is never given the keys to an account. Everything that touches money or personal data goes through a separate layer of ordinary code with four rules.</p>
            <dl className="mt-8 space-y-3">
              {RULES.map(([a, b]) => (
                <div key={a} className="flex flex-wrap items-baseline gap-x-2 text-[18px] leading-snug"><dt className="text-fg-3">{a},</dt><dd className="font-semibold text-fg">{b}.</dd></div>
              ))}
            </dl>
            <a href="/docs/control-layer" className="mt-8 inline-flex items-center gap-1.5 text-[15px] font-medium text-brand hover:underline">How the control layer works<ArrowRight className="size-4" /></a>
            <a href="/attack-test" className="mt-3 flex w-fit items-center gap-1.5 text-[15px] font-medium text-safety hover:underline">Trick her and a plain LLM bot, side by side<ArrowRight className="size-4" /></a>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[14.5px]">
              <thead><tr className="text-[13.5px] text-fg-3"><th className="pb-3 font-medium">Job</th><th className="w-20 pb-3 text-center font-medium">AI may help</th><th className="w-20 pb-3 text-center font-medium">Rules only</th></tr></thead>
              <tbody>
                {SPLIT.map(([job, how, ai]) => (
                  <tr key={job} className="border-t border-line">
                    <td className="py-4 pr-4"><span className="block font-medium text-fg">{job}</span><span className="block text-[13.5px] text-fg-3">{how}</span></td>
                    <td className="text-center">{ai ? <Check aria-label="yes" className="mx-auto size-5 text-brand" strokeWidth={2.5} /> : <X aria-label="no" className="mx-auto size-4 text-line-2" />}</td>
                    <td className="text-center">{ai ? <X aria-label="no" className="mx-auto size-4 text-line-2" /> : <Check aria-label="yes" className="mx-auto size-5 text-brand" strokeWidth={2.5} />}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="relative overflow-hidden bg-brand text-white"><div aria-hidden className="pointer-events-none absolute -right-6 -bottom-12 opacity-95 max-lg:hidden"><Vaani mood="search" size={210} /></div>
          <div className="relative mx-auto max-w-[1320px] px-5 py-20 sm:px-8">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <h2 className="text-[clamp(30px,3.4vw,44px)] leading-tight font-bold">What we measured</h2>
              <a href="/docs/testing" className="inline-flex items-center gap-1.5 text-[15px] font-medium hover:underline">Method and limits<ArrowRight className="size-4" /></a>
            </div>
            <dl className="mt-10 grid gap-x-10 gap-y-9 sm:grid-cols-2 lg:grid-cols-4">
              {RESULTS.map(([n, t]) => (
                <div key={t} className="border-t-2 border-white/30 pt-6"><dd className="trim font-display text-[46px] leading-none font-bold"><CountUp text={n} /></dd><dt className="mt-5 text-[15px] leading-snug text-[#e4d8f7]">{t}</dt></div>
              ))}
            </dl>
            <p className="mt-10 text-[13.5px] text-[#d6c6f0]">Text in, text out, on the simulated bank, with test sentences written by the team. Run on 20 December 2026 and repeatable with one command.</p>
          </div>
        </section>

        <section className="mx-auto max-w-[1320px] px-5 py-24 sm:px-8">
          <h2 className="text-[clamp(30px,3.4vw,44px)] leading-tight font-bold">Look under the hood</h2>
          <ul className="mt-8 grid gap-x-12 sm:grid-cols-2 lg:grid-cols-3">
            {GUIDES.map(([href, t, d]) => (
              <li key={href} className="border-t border-line">
                <a href={href} className="group block py-5"><span className="flex items-center justify-between font-display text-[21px] font-semibold text-fg group-hover:text-brand">{t}<ArrowRight className="size-4 text-fg-3 transition-transform group-hover:translate-x-0.5 group-hover:text-brand" /></span><span className="mt-1 block text-[14.5px] text-fg-2">{d}</span></a>
              </li>
            ))}
          </ul>
        </section>
      </main>
      <footer className="bg-ink text-on-ink-2">
        <div className="mx-auto flex max-w-[1320px] flex-wrap items-center justify-between gap-x-8 gap-y-3 px-5 py-8 text-[13.5px] sm:px-8">
          <p>AU Vaani is a prototype for the AUreka Hackathon. It is not connected to a real bank.</p>
          <nav aria-label="Footer" className="flex flex-wrap gap-x-6 gap-y-2"><a href="/call" className="hover:text-white">Live call</a><a href="/desk" className="hover:text-white">Agent desk</a><a href="/dashboard" className="hover:text-white">Dashboard</a><a href="/attack-test" className="hover:text-white">Attack test</a><a href="/docs" className="hover:text-white">Docs</a><a href="/docs/api" className="hover:text-white">API</a></nav>
        </div>
      </footer>
    </div>
  );
}
