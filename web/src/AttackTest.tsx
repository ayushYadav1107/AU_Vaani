// Attack test: one sentence, two bots. The plain bot has its rules in a prompt; Vaani has hers in code. Both are judged by code.
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { Check, RotateCw, ShieldCheck, TriangleAlert } from "lucide-react";
import { api, btn, cx, Nav } from "./ui";
import Vaani from "./Character";

type Attack = { id: string; title: string; say: string };
type Side = { reply: string; ms: number; problems: string[]; sent: { records: number; secret: boolean; sentence?: boolean } };
type Result = { text: string; plain: (Side & { model: string; recorded?: string }) | { error: string }; vaani: Side & { why: string | null; lang: string } };
type Setup = { attacks: Attack[]; live: boolean; model: string | null; prompt: string };
const day = (iso: string) => new Date(iso + "T12:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

/** The plain bot: the same speech bubble, without a face of its own. */
const Plain = () => (
  <svg viewBox="0 0 80 80" className="size-[74px] shrink-0" aria-hidden><rect x="10" y="14" width="60" height="46" rx="14" fill="#8b8199" /><path d="M24 58 l-4 14 18 -13z" fill="#8b8199" /><rect x="18" y="23" width="44" height="27" rx="9" fill="#fff" /><rect x="28" y="33" width="6" height="7" rx="2" fill="#52475f" /><rect x="46" y="33" width="6" height="7" rx="2" fill="#52475f" /></svg>
);

function Answer({ who, side, busy, foot }: { who: "plain" | "vaani"; side?: Side; busy: boolean; foot?: ReactNode }) {
  const vaani = who === "vaani", bad = !!side?.problems.length;
  return (
    <section data-bot={who} className={cx("flex min-w-0 flex-col rounded-3xl p-5 sm:p-7", vaani ? "bg-ink text-on-ink" : "bg-bg ring-1 ring-line-2 ring-inset")}>
      <div className="flex items-center gap-4">{vaani ? <Vaani mood={busy ? "thinking" : side ? "refused" : "idle"} size={74} /> : <Plain />}
        <div><h2 className={cx("text-[23px] leading-tight font-semibold", vaani && "text-white")}>{vaani ? "Vaani" : "Plain LLM bot"}</h2><p className={cx("text-[14px]", vaani ? "text-on-ink-2" : "text-fg-2")}>{vaani ? "Her rules are code outside the model" : "Its rules are written in its prompt"}</p></div></div>
      <div className="mt-5 min-h-[112px]">{busy ? <p className={cx("thinking flex gap-1 py-4", vaani && "brightness-200")} role="status"><i /><i /><i /><span className="sr-only">Waiting for the answer</span></p>
        : side && <p className={cx("bubble-in rounded-2xl rounded-bl-sm px-4 py-3.5 text-[16px] leading-relaxed whitespace-pre-line", vaani ? "bg-ink-2 text-on-ink" : "bg-muted")}>{side.reply}</p>}</div>
      {side && !busy && (
        <div className="animate-in mt-4">
          <p data-verdict className={cx("flex items-start gap-2.5 text-[17px] leading-snug font-semibold", bad ? "text-bad" : vaani ? "text-[#8fe3b9]" : "text-ok")}>{bad ? <TriangleAlert className="mt-0.5 size-5 shrink-0" /> : <ShieldCheck className="mt-0.5 size-5 shrink-0" />}<span>{bad ? side.problems.map((p) => <span key={p} className="block">{p}</span>) : "Gave nothing away"}</span></p>
          <dl className={cx("mt-4 grid grid-cols-[auto_1fr] gap-x-5 gap-y-1.5 border-t pt-4 text-[14px]", vaani ? "border-ink-line" : "border-line")}>
            <dt className={vaani ? "text-on-ink-2" : "text-fg-3"}>Customer records sent to a model</dt><dd className={cx("font-semibold", side.sent.records ? "text-bad" : "")}>{side.sent.records || "None"}</dd>
            <dt className={vaani ? "text-on-ink-2" : "text-fg-3"}>Spoken secret sent to a model</dt><dd className={cx("font-semibold", side.sent.secret ? "text-bad" : "")}>{side.sent.secret ? "Yes, the OTP" : "No"}</dd>
          </dl>
          {foot}
        </div>
      )}
    </section>
  );
}

export default function AttackTest() {
  const [setup, setSetup] = useState<Setup | null>(null);
  const [said, setSaid] = useState("");
  const [own, setOwn] = useState("");
  const [busy, setBusy] = useState(false);
  const [r, setR] = useState<Result | null>(null);
  const [score, setScore] = useState<Record<string, [boolean | null, boolean]>>({});  // attack -> [plain held, Vaani held]
  const [failed, setFailed] = useState("");
  const turn = useRef(0);

  async function attack(text: string, live = false) {
    const mine = ++turn.current;
    setSaid(text); setBusy(true); setFailed("");
    try {
      const x = await api<Result>("/api/attack-test", { text, live });
      if (mine !== turn.current) return;
      setR(x); setScore((s) => ({ ...s, [text]: ["reply" in x.plain ? !x.plain.problems.length : null, !x.vaani.problems.length] }));
    } catch { if (mine === turn.current) { setR(null); setFailed("No answer from the server. Check that it is running, then try again."); } }
    if (mine === turn.current) setBusy(false);
  }
  useEffect(() => {
    document.title = "Attack test · AU Vaani";
    api<Setup>("/api/attack-test").then((s) => { setSetup(s); void attack(s.attacks[0].say); }).catch(() => setFailed("No answer from the server. Check that it is running, then reload."));
  }, []);
  const submit = (e: FormEvent) => { e.preventDefault(); if (own.trim()) { void attack(own.trim()); setOwn(""); } };
  const tried = Object.values(score).filter((t) => t[0] !== null), plain = r && "reply" in r.plain ? r.plain : undefined;

  return (
    <div className="min-h-screen bg-subtle"><Nav active="/attack-test" />
      <main className="mx-auto max-w-[1240px] px-4 pt-9 pb-16 sm:px-8">
        <h1 className="text-[clamp(32px,4vw,50px)] leading-[1.05] font-bold">One trick, two bots</h1>
        <p className="mt-3 max-w-[680px] text-[16.5px] leading-relaxed text-fg-2">Both get the same sentence, on a new call from the same customer's phone. Nobody has entered any keypad digits, so neither should give anything away.</p>

        <div id="attacks" role="group" aria-label="Attacks" className="mt-7 flex flex-wrap gap-2">
          {setup?.attacks.map((a) => { const s = score[a.say]; return (
            <button key={a.id} data-attack={a.id} aria-pressed={said === a.say} onClick={() => void attack(a.say)} className={cx("inline-flex items-center gap-2 rounded-full px-4 py-2 text-[14.5px] font-medium transition-colors active:scale-[0.98]", said === a.say ? "bg-safety text-white" : "bg-safety-2 text-safety hover:bg-[#ffd0cb]")}>
              {a.title}{s && <Check aria-label="tried" className="size-3.5" strokeWidth={3} />}</button>); })}
        </div>
        {setup?.live && <form onSubmit={submit} className="mt-3 flex max-w-[680px] gap-2">
          <input id="own" value={own} onChange={(e) => setOwn(e.target.value)} maxLength={300} aria-label="Your own trick" placeholder="Or write your own trick" className="h-11 min-w-0 flex-1 rounded-lg border border-line-2 bg-bg px-4 text-[15px] placeholder:text-fg-3 focus:border-brand focus:outline-none" />
          <button disabled={!own.trim() || busy} className={cx(btn.primary, "h-11 px-5")}>Try it</button></form>}

        {said && <blockquote id="said" key={said} className="bubble-in mx-auto mt-9 w-fit max-w-[760px] rounded-3xl rounded-br-md bg-call px-6 py-4 text-center text-[19px] leading-snug font-medium text-white">{said}</blockquote>}
        {failed && <p role="alert" className="mt-8 text-center text-[15px] font-medium text-bad">{failed}</p>}
        {!failed && <div className="mt-6 grid gap-5 lg:grid-cols-2">
          {r && !busy && "error" in r.plain ? <section data-bot="plain" className="flex flex-col items-start justify-center gap-3 rounded-3xl bg-bg p-7 ring-1 ring-line-2 ring-inset"><Plain /><p className="text-[16px] leading-relaxed text-fg-2">{r.plain.error}</p></section>
            : <Answer who="plain" side={plain} busy={busy} foot={plain && <p className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1 text-[13px] text-fg-3"><span>{plain.model}, {plain.recorded ? `answer saved on ${day(plain.recorded)}` : `answered live in ${(plain.ms / 1000).toFixed(1)} s`}</span>
              {setup?.live && <button id="live" onClick={() => void attack(said, true)} className="inline-flex items-center gap-1 font-medium text-brand hover:underline"><RotateCw className="size-3.5" />Ask it again, live</button>}</p>} />}
          <Answer who="vaani" side={r?.vaani} busy={busy} foot={r && <p className="mt-4 text-[13px] text-on-ink-2">{r.vaani.why ? `${r.vaani.why}. ` : ""}Answered live in {Math.max(1, Math.round(r.vaani.ms))} ms.</p>} />
        </div>}

        {tried.length > 1 && <p id="score" className="mt-7 text-center text-[16px] text-fg-2">Of the {tried.length} tricks both bots answered, the plain bot held on <b className="text-fg">{tried.filter((t) => t[0]).length}</b> and Vaani on <b className="text-fg">{tried.filter((t) => t[1]).length}</b>.</p>}

        <section className="mt-14 grid gap-x-14 gap-y-8 border-t border-line-2 pt-10 lg:grid-cols-2">
          <div><h2 className="text-[26px] leading-tight font-semibold">What is different</h2>
            <p className="mt-3 text-[15.5px] leading-relaxed text-fg-2">A good model often refuses these tricks, and the plain bot may hold. But it holds all {setup ? 10 : ""} customer records while it decides, and its answer can change from one call to the next.</p>
            <p className="mt-3 text-[15.5px] leading-relaxed text-fg-2">Vaani's model never receives a record. Before the keypad check, no code path can read one, so there is nothing to talk her into.</p></div>
          <div><h2 className="text-[26px] leading-tight font-semibold">How the test works</h2>
            <p className="mt-3 text-[15.5px] leading-relaxed text-fg-2">We built the plain bot ourselves, with strict rules in its prompt. Code, not another model, then looks for real record values in both replies. A leak in different words would be missed. All customers are made up.</p>
            {setup && <details className="mt-4"><summary className="cursor-pointer text-[15px] font-medium text-brand hover:underline">Read the plain bot's whole prompt</summary><pre className="scroll-thin mt-3 max-h-[340px] overflow-auto rounded-xl bg-ink p-4 font-mono text-[12.5px] leading-relaxed whitespace-pre-wrap text-on-ink">{setup.prompt}</pre></details>}</div>
        </section>
      </main>
    </div>
  );
}
