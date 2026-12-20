// Agent desk: the other end of a transfer. A call Vaani hands over appears here at once, with what the agent needs to carry on.
import { useEffect, useRef, useState } from "react";
import { Check, Copy, Headphones, PhoneCall, PlayCircle, ShieldAlert, ShieldCheck, Volume2 } from "lucide-react";
import { api, btn, cx, LANG, Shell, Status } from "./ui";
import Vaani from "./Character";
import { sampleTransfer } from "./sample";
import { Voice } from "./voice";

type Item = {
  call_id: string; at: number; caller_masked: string; customer_ref: string | null; verified: boolean; team: string; team_name: string; reason: string; refused: number;
  summary: { who: string; need: string; done: string[]; why_transferred: string; language: string }; status: "waiting" | "taken" | "closed"; waited_s: number | null;
  advice: { steps: string[]; opening: string; language: string };
};
const TEAM: Record<string, string> = { cards: "bg-cards-2 text-cards", loans: "bg-products-2 text-products", deposits: "bg-money-2 text-money", disputes: "bg-safety-2 text-safety", care: "bg-people-2 text-people" };
const FRESH = 15 * 60;  // seconds; after that nobody is still on the line
const title = (t: string) => t[0].toUpperCase() + t.slice(1);
const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const when = (ts: number) => { const d = new Date(ts * 1000), t = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }); return d.toDateString() === new Date().toDateString() ? t : `${d.toLocaleDateString([], { day: "numeric", month: "short" })}, ${t}`; };

export default function Desk() {
  const [items, setItems] = useState<Item[] | null>(null);
  const [live, setLive] = useState(0);
  const [ok, setOk] = useState(true);
  const [sel, setSel] = useState<string | null>(null);
  const [talk, setTalk] = useState<{ id: string; events: any[] } | null>(null);
  const [now, setNow] = useState(Date.now() / 1000);
  const [busy, setBusy] = useState("");
  const [copied, setCopied] = useState(false);
  const seen = useRef<Set<string> | null>(null);
  const voice = useRef<Voice>(null); voice.current ??= new Voice({ onSpeaking: () => {} } as any);
  const selRef = useRef(sel); selRef.current = sel;

  async function refresh() {
    try {
      const day = Math.floor(Date.now() / 1000) - 86400;
      const [list, s] = await Promise.all([api<Item[]>("/api/desk"), api(`/api/stats?since=${day}`)]);
      const fresh = seen.current && list.find((i) => i.status === "waiting" && !seen.current!.has(i.call_id));
      if (fresh && navigator.userActivation?.hasBeenActive) voice.current!.chime("done");  // browsers allow sound only after a click
      seen.current = new Set(list.map((i) => i.call_id));
      setItems(list); setLive(s.live.length); setOk(true);
      const working = list.find((i) => i.call_id === selRef.current && i.status === "taken");
      if (!working && (fresh || !list.some((i) => i.call_id === selRef.current))) setSel((fresh || list.find((i) => i.status !== "closed") || list[0])?.call_id ?? null);
    } catch { setOk(false); }
  }
  useEffect(() => {
    void refresh();
    const a = setInterval(refresh, 1500), b = setInterval(() => setNow(Date.now() / 1000), 1000);
    return () => { clearInterval(a); clearInterval(b); voice.current!.hush(); };
  }, []);
  const it = items?.find((i) => i.call_id === sel);
  useEffect(() => { if (sel) api(`/api/calls/${sel}`).then((d) => setTalk({ id: sel, events: d.events })).catch(() => {}); }, [sel, it?.status]);

  const waiting = items?.filter((i) => i.status === "waiting" && now - i.at < FRESH) ?? [];
  const mine = items?.filter((i) => i.status === "taken") ?? [];
  const earlier = items?.filter((i) => !waiting.includes(i) && !mine.includes(i)) ?? [];
  useEffect(() => { document.title = `${waiting.length ? `(${waiting.length}) ` : ""}Agent desk · AU Vaani`; }, [waiting.length]);

  const act = async (what: "take" | "close") => { if (!it) return; setBusy(what); await api(`/api/desk/${it.call_id}/${what}`, {}).catch(() => setOk(false)); if (what === "close" && waiting[0]) { selRef.current = waiting[0].call_id; setSel(waiting[0].call_id); } await refresh(); setBusy(""); };
  async function sample() { setBusy("sample"); try { await sampleTransfer(); } catch { setOk(false); } await refresh(); setBusy(""); }
  const copy = async () => { await navigator.clipboard?.writeText(it!.advice.opening).catch(() => {}); setCopied(true); setTimeout(() => setCopied(false), 1600); };

  const row = (i: Item) => (
    <li key={i.call_id} className="animate-in">
      <button data-transfer={i.call_id} aria-pressed={i.call_id === sel} onClick={() => setSel(i.call_id)} className={cx("w-full rounded-xl px-3 py-3 text-left transition-colors", i.call_id === sel ? "bg-brand-2" : "hover:bg-muted")}>
        <span className="flex items-baseline gap-2"><span className="min-w-0 flex-1 truncate text-[15px] font-semibold">{i.summary.need}</span>
          <span className={cx("tnum shrink-0 font-mono text-[12px]", waiting.includes(i) ? "font-medium text-live" : "text-fg-3")}>{waiting.includes(i) ? clock(now - i.at) : when(i.at)}</span></span>
        <span className="mt-1.5 flex items-center gap-2 text-[13px] text-fg-2"><span className={cx("rounded-md px-1.5 py-0.5 text-[12px] font-medium", TEAM[i.team] ?? TEAM.care)}>{title(i.team_name)}</span><span className="truncate">{i.verified ? i.summary.who.split(" (")[0] : "Not verified"}, {LANG[i.advice.language]}</span></span>
      </button>
    </li>
  );
  const group = (name: string, list: Item[], empty?: string) => (list.length > 0 || empty) && (
    <section><h2 className="px-3 pt-4 pb-1.5 text-[15px] font-semibold">{name} <span className="tnum font-normal text-fg-3">{list.length}</span></h2>{list.length ? <ul>{list.map(row)}</ul> : <p className="px-3 pb-2 text-[13.5px] text-fg-3">{empty}</p>}</section>
  );
  const fresh = it && waiting.includes(it);

  return (
    <Shell active="/desk" title="Agent desk" sub="Calls Vaani hands to a person arrive here."
      actions={<><span className="hidden sm:inline"><Status plain tone={!ok ? "bad" : live ? "live" : "neutral"} pulse={ok && live > 0}>{!ok ? "Server not reachable" : live ? `Vaani is on ${live} call${live > 1 ? "s" : ""}` : "No calls right now"}</Status></span>
        <button id="sampleTransfer" onClick={sample} disabled={!!busy} className={btn.secondary}><PlayCircle className="size-4" />{busy === "sample" ? "Calling…" : "Send a sample call"}</button></>}>
      <main className="grid min-h-0 flex-1 overflow-auto bg-subtle lg:grid-cols-[320px_minmax(0,1fr)] lg:overflow-hidden">
        <aside id="queue" aria-label="Transfers" className="scroll-thin border-line bg-bg px-2 pb-4 max-lg:border-b lg:overflow-auto lg:border-r">
          {group("Waiting", waiting, "Nobody is waiting.")}{group("With you", mine)}{group("Earlier", earlier.slice(0, 12))}
        </aside>

        {!it ? (
          <section className="grid place-items-center px-6 py-14 text-center"><div>
            <Vaani mood={items ? "idle" : "thinking"} size={150} className="mx-auto" />
            <h2 className="mt-4 text-[24px] font-semibold">{items ? "No transfers yet" : "Loading…"}</h2>
            {items && <p className="mx-auto mt-2 max-w-[440px] text-[15px] leading-relaxed text-fg-2">Leave this page open, start a call in another tab or on another device, and ask for a person. Or send a sample call.</p>}
            {items && <div className="mt-5 flex flex-wrap justify-center gap-3"><button onClick={sample} disabled={!!busy} className={btn.primary}>Send a sample call</button><a href="/call" target="_blank" className={btn.secondary}><PhoneCall className="size-4" />Start a call in a new tab</a></div>}
          </div></section>
        ) : (
          <section key={it.call_id} id="transfer" className="scroll-thin animate-in px-4 py-5 sm:px-7 lg:overflow-auto"><div className="mx-auto max-w-[1080px]">
            <div className={cx("flex flex-wrap items-center gap-x-5 gap-y-4 rounded-2xl p-5 text-white transition-colors duration-500 sm:px-6", it.status === "taken" ? "bg-[#14503a]" : "bg-ink")}>
              <span className={cx("grid size-12 shrink-0 place-items-center rounded-full bg-white/12", fresh && "animate-pulse")}><Headphones className="size-6" /></span>
              <div className="min-w-0 flex-1 basis-[240px]">
                <p className="font-display text-[24px] leading-tight font-semibold">{it.verified ? it.summary.who.split(" (")[0] : "Caller"}: {it.summary.need.toLowerCase()}</p>
                <p className="mt-1 text-[14px] text-white/75">{it.status === "taken" ? `You picked up after ${Math.round(it.waited_s!)} s` : it.status === "closed" ? `Closed. They waited ${Math.round(it.waited_s ?? 0)} s.` : fresh ? `Waiting for ${clock(now - it.at)}` : `Called ${when(it.at)}, nobody picked up`}, from {it.caller_masked}</p>
              </div>
              {it.status === "waiting" && <button id="take" onClick={() => act("take")} disabled={!!busy} className={cx(btn.call, "h-11 px-5 text-[15px]")}><PhoneCall className="size-4" />Take the call</button>}
              {it.status === "taken" && <button id="close" onClick={() => act("close")} disabled={!!busy} className="inline-flex h-11 items-center gap-2 rounded-lg bg-white px-5 text-[15px] font-medium text-[#14503a] hover:bg-white/90"><Check className="size-4" />Done with this call</button>}
            </div>

            <div className={cx("mt-4 flex items-center gap-3 rounded-xl px-4 py-3 text-[15px] font-medium", it.verified ? "bg-money-2 text-money" : "bg-[#fff1d6] text-warn")}>{it.verified ? <ShieldCheck className="size-5 shrink-0" /> : <ShieldAlert className="size-5 shrink-0" />}{it.advice.steps[0]}</div>

            <div className="mt-5 grid gap-x-9 gap-y-7 xl:grid-cols-[1fr_1.05fr]">
              <div>
                <h3 className="text-[18px] font-semibold">What to do next</h3>
                <ol className="mt-3 space-y-2.5">{it.advice.steps.slice(1).map((s, i) => <li key={s} className="flex gap-3 text-[15px] leading-snug"><span className="grid size-6 shrink-0 place-items-center rounded-full bg-brand text-[13px] font-semibold text-white">{i + 1}</span><span className="pt-0.5">{s}</span></li>)}</ol>
                <h3 className="mt-7 text-[18px] font-semibold">Start with, in {LANG[it.advice.language]}</h3>
                <blockquote lang={it.advice.language === "hinglish" ? undefined : it.advice.language} className="mt-3 rounded-2xl rounded-bl-sm bg-brand-2 px-4 py-3.5 text-[16px] leading-relaxed">{it.advice.opening}</blockquote>
                <div className="mt-2 flex gap-1"><button onClick={() => voice.current!.speak(it.advice.opening, it.advice.language)} className={btn.ghost}><Volume2 className="size-4" />Hear it</button><button onClick={copy} className={btn.ghost}>{copied ? <Check className="size-4 text-ok" /> : <Copy className="size-4" />}{copied ? "Copied" : "Copy"}</button></div>
                <h3 className="mt-7 text-[18px] font-semibold">What Vaani already did</h3>
                <ul className="mt-3 space-y-2 text-[15px]">{it.summary.done.map((d) => { const none = d.startsWith("Nothing"); return <li key={d} className="flex gap-2.5">{!none && <Check className="mt-0.5 size-4 shrink-0 text-ok" strokeWidth={3} />}<span className={none ? "text-fg-2" : ""}>{d}</span></li>; })}</ul>
                <p className="mt-4 text-[14px] text-fg-2">Transferred because: {it.summary.why_transferred.toLowerCase()}.{it.refused > 0 && ` Vaani also refused ${it.refused} request${it.refused > 1 ? "s" : ""} on this call.`}</p>
              </div>
              <div className="min-w-0">
                <div className="flex items-baseline justify-between gap-3"><h3 className="text-[18px] font-semibold">The conversation</h3><a href={`/dashboard?call=${it.call_id}`} className="text-[13.5px] font-medium text-brand hover:underline">Every decision</a></div>
                <ol id="talk" className="mt-3 space-y-2.5 rounded-2xl border border-line bg-bg p-4">
                  {talk?.id === it.call_id && talk.events.filter((e) => ["caller", "bot", "dtmf"].includes(e.kind) || e.status === "blocked").map((e) => e.kind === "caller" || e.kind === "bot"
                    ? <li key={e.id} className={cx("flex", e.kind === "caller" && "justify-end")}><p className={cx("max-w-[86%] rounded-2xl px-3.5 py-2 text-[14.5px] leading-relaxed", e.kind === "bot" ? "rounded-bl-sm bg-brand-2" : "rounded-br-sm bg-ink text-white")}><span className="sr-only">{e.kind === "bot" ? "Vaani: " : "Caller: "}</span>{e.label}</p></li>
                    : <li key={e.id} className={cx("text-center text-[12.5px]", e.status === "blocked" ? "font-medium text-bad" : "text-fg-3")}>{e.kind === "dtmf" ? "Digits entered on the keypad, not shown to anyone" : `Refused: ${e.label}`}</li>)}
                </ol>
              </div>
            </div>
            <p className="mt-8 text-[13px] text-fg-3">The steps are examples for the demo, not bank procedure. Picking up here doesn't connect a real phone line.</p>
          </div></section>
        )}
      </main>
    </Shell>
  );
}
