// The dashboard's own panels. Series colours follow the outcome everywhere: s1 resolved, s2 transferred, s3 ended early.
import { useEffect, useState } from "react";
import { ArrowUpRight, BookOpen, Check, CircleHelp, KeyRound, PhoneForwarded, ServerCrash, ShieldX, type LucideIcon } from "lucide-react";
import { cx, INTENT, LANG } from "./ui";

export const ENDS = [["resolved", "Resolved", "var(--color-s1)"], ["transferred", "To a person", "var(--color-s2)"], ["ended", "Ended early", "var(--color-s3)"]] as const;
type Journey = { intent: string; calls: number; resolved: number; transferred: number; ended: number; avg_turns: number; asked_again: number };
const name = (i: string) => INTENT[i] ?? i;

/** Share of calls by how they ended, as a ring with the one number that matters in the middle. */
export function Ring({ s }: { s: any }) {
  const [on, setOn] = useState(false);
  useEffect(() => { const id = requestAnimationFrame(() => setOn(true)); return () => cancelAnimationFrame(id); }, []);
  const parts = [s.resolved_by_vaani, s.transferred, s.abandoned], n = s.total_calls || 1, R = 70, C = 2 * Math.PI * R, GAP = 5;
  let at = 0;
  return (
    <div className="flex flex-wrap items-center justify-center gap-x-7 gap-y-4">
      <div className="relative size-[176px] shrink-0">
        <svg viewBox="0 0 176 176" className="size-full -rotate-90" role="img" aria-label={ENDS.map(([, t], i) => `${parts[i]} ${t}`).join(", ")}>
          <circle cx="88" cy="88" r={R} fill="none" stroke="var(--color-ink-line)" strokeWidth="15" />
          {ENDS.map(([k], i) => {
            const len = (parts[i] / n) * C, from = at; at += len;
            return len > 0 && <circle key={k} cx="88" cy="88" r={R} fill="none" stroke={["#9b6be0", "#ee7420", "#3f9fc6"][i]} strokeWidth="15" strokeDasharray={`${on ? Math.max(1, len - (len < C ? GAP : 0)) : 0} ${C}`} strokeDashoffset={-from} style={{ transition: "stroke-dasharray 0.9s var(--ease-out)" }} />;
          })}
        </svg>
        <div className="absolute inset-0 grid place-content-center text-center"><span className="text-[40px] leading-none font-semibold text-white">{Math.round(s.containment_pct)}%</span><span className="mt-1.5 text-[12.5px] text-on-ink-2">without a person</span></div>
      </div>
      <dl className="space-y-2 text-[14px]">{ENDS.map(([k, t], i) => <div key={k} className="flex items-center gap-2.5"><i aria-hidden className="block size-2.5 rounded-[3px]" style={{ background: ["#9b6be0", "#ee7420", "#3f9fc6"][i] }} /><dd className="w-7 text-right font-semibold text-white">{parts[i]}</dd><dt className="text-on-ink-2">{t}</dt></div>)}</dl>
    </div>
  );
}

const ago = (ts: number) => { const s = Math.max(0, Math.round(Date.now() / 1000 - ts)); return s < 60 ? "now" : s < 3600 ? `${Math.floor(s / 60)} min` : s < 86400 ? `${Math.floor(s / 3600)} h` : `${Math.floor(s / 86400)} d`; };
const LOOK: Record<string, [LucideIcon, string]> = { control: [ShieldX, "bg-[#5a1f3a] text-[#ff9db5]"], escalation: [PhoneForwarded, "bg-[#54301a] text-[#ffb27a]"], auth: [KeyRound, "bg-[#1f3d6b] text-[#93cdfb]"], action: [Check, "bg-[#14503a] text-[#8fe3b9]"], kb: [BookOpen, "bg-[#3d2a66] text-[#d3b8ff]"], tool: [ServerCrash, "bg-[#5a1f3a] text-[#ff9db5]"] };
const SAY: [RegExp, string][] = [[/^Outcome verified.*/, "Change made and checked with the bank"], [/^Caller verified.*/, "Caller verified"], [/^Answer grounded in [^›]+› (.+)/, "Answered: $1"], [/^Rate sheet lookup.*/, "Answered from the rate sheet"], [/^No grounded answer.*/, "Didn't know, said so"], [/^Warm transfer → (.+)/, "Handed to the $1"], [/^(\w+) failed: .*/, "Bank didn't answer"], [/^Blocked: (.+)/, "Refused: $1"]];
const plain = (a: any) => { for (const [rx, to] of SAY) if (rx.test(a.label)) return a.label.replace(rx, to); return a.kind === "control" ? `Refused: ${a.label.split(":")[0]}` : a.label; };

/** Notable decisions across all calls, newest first. Opens the call it belongs to. */
export function Feed({ s, onOpen }: { s: any; onOpen: (id: string) => void }) {
  return (
    <div className="flex min-h-0 min-w-0 flex-col">
      <h2 className="mb-2.5 flex items-center gap-2.5 text-[17px] font-semibold text-white"><span className="relative flex size-2.5"><i className={cx("absolute size-full rounded-full", s.live.length ? "animate-ping bg-live" : "bg-transparent")} /><i className={cx("relative size-2.5 rounded-full", s.live.length ? "bg-live" : "bg-ink-line")} /></span>{s.live.length ? `${s.live.length} call${s.live.length === 1 ? "" : "s"} right now` : "Latest decisions"}</h2>
      <ul id="feed" className="scroll-thin -mr-2 max-h-[236px] flex-1 space-y-0.5 overflow-auto pr-2">
        {s.activity.length === 0 && <li className="py-6 text-[14px] text-on-ink-2">Nothing yet. Decisions appear here while calls are going on.</li>}
        {s.activity.map((a: any) => {
          const key = a.kind === "kb" && a.status === "warn" ? "unknown" : a.kind, [Icon, look] = LOOK[key] ?? [CircleHelp, "bg-ink-line text-on-ink-2"];
          return (
            <li key={`${a.ts}${a.label}`} className="animate-in"><button onClick={() => onOpen(a.call_id)} className="flex w-full items-center gap-3 rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-ink-line/60">
              <span className={cx("grid size-7 shrink-0 place-items-center rounded-full", look)}><Icon className="size-3.5" strokeWidth={2.2} /></span>
              <span className="min-w-0 flex-1 truncate text-[13.5px] text-on-ink">{plain(a)}</span><span className="shrink-0 text-[12px] text-on-ink-2">{ago(a.ts)}</span></button></li>
          );
        })}
      </ul>
    </div>
  );
}

/** The safety rules, checked against every logged event. Green only while the count is zero. */
export function SafetyChecks({ s }: { s: any }) {
  const c = s.checks, rules: [string, number][] = [["Personal data shown before verification", c.data_before_verification], ["Changes made without a yes", c.actions_without_yes], ["Long numbers left in the log", c.long_numbers]];
  return (
    <section aria-labelledby="checks" id="safety" className="rounded-2xl border border-line bg-bg p-5">
      <div className="mb-4 flex flex-wrap items-baseline justify-between gap-x-4"><h2 id="checks" className="text-[18px] font-semibold">Safety rules, checked on every call</h2><p className="text-[13px] text-fg-3">{c.events_checked.toLocaleString()} logged events checked just now</p></div>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {rules.map(([t, v]) => (
          <div key={t} className={cx("flex items-center gap-3.5 rounded-xl px-4 py-3.5", v ? "bg-safety-2" : "bg-[#e3f6ec]")}>
            <span className={cx("grid size-9 shrink-0 place-items-center rounded-full text-white", v ? "bg-bad" : "bg-ok")}>{v ? <ShieldX className="size-4.5" /> : <Check className="size-4.5" strokeWidth={3} />}</span>
            <p className="text-[13.5px] leading-snug text-fg-2"><span className="block text-[24px] leading-tight font-semibold text-fg">{v}</span>{t}</p>
          </div>
        ))}
        <div className="flex items-center gap-3.5 rounded-xl bg-brand-2 px-4 py-3.5"><span className="grid size-9 shrink-0 place-items-center rounded-full bg-brand text-white"><ShieldX className="size-4.5" /></span><p className="text-[13.5px] leading-snug text-fg-2"><span className="block text-[24px] leading-tight font-semibold text-fg">{s.control_blocks}</span>Requests refused</p></div>
      </div>
    </section>
  );
}

/** What callers wanted (left) flowing into how it ended (right). Band width is the number of calls. */
export function Flow({ journeys }: { journeys: Journey[] }) {
  const [hot, setHot] = useState<string | null>(null);
  const rows = journeys.length > 7 ? [...journeys.slice(0, 6), journeys.slice(6).reduce((a, j) => ({ ...a, calls: a.calls + j.calls, resolved: a.resolved + j.resolved, transferred: a.transferred + j.transferred, ended: a.ended + j.ended }), { intent: "Everything else", calls: 0, resolved: 0, transferred: 0, ended: 0, avg_turns: 0, asked_again: 0 })] : journeys;
  const total = rows.reduce((a, j) => a + j.calls, 0);
  if (!total) return <p className="py-16 text-center text-[14px] text-fg-3">No finished conversations in this period.</p>;
  const H = Math.max(300, rows.length * 52), gapL = 14, gapR = 34;
  const ends = ENDS.map(([k, t, col]) => ({ k, t, col, n: rows.reduce((a, j) => a + j[k], 0) })).filter((e) => e.n);
  const u = Math.min((H - gapL * (rows.length - 1)) / total, (H - gapR * (ends.length - 1)) / total);
  let y = (H - total * u - gapL * (rows.length - 1)) / 2;
  const left = rows.map((j) => { const top = y; y += j.calls * u + gapL; return { j, top, used: 0 }; });
  y = (H - total * u - gapR * (ends.length - 1)) / 2;
  const right = ends.map((e) => { const top = y; y += e.n * u + gapR; return { ...e, top, used: 0 }; });
  const bands = left.flatMap((l) => right.filter((r) => l.j[r.k] > 0).map((r) => { const h = l.j[r.k] * u, a = l.top + l.used, b = r.top + r.used; l.used += h; r.used += h; return { id: `${l.j.intent}|${r.k}`, from: l.j.intent, to: r.k, col: r.col, n: l.j[r.k], d: `M0 ${a} C45 ${a} 55 ${b} 100 ${b} L100 ${b + h} C55 ${b + h} 45 ${a + h} 0 ${a + h} Z` }; }));
  const lit = (from: string, to: string) => hot === null || hot === from || hot === to || hot === `${from}|${to}`;
  const tip = bands.find((b) => b.id === hot);
  return (
    <div id="flowchart" onMouseLeave={() => setHot(null)}>
      <div className="mb-2 flex justify-between text-[13px] text-fg-3"><span>What callers wanted</span><span>How it ended</span></div>
      <div className="grid grid-cols-[minmax(104px,170px)_1fr_minmax(88px,120px)] gap-x-3">
        <div className="relative" style={{ height: H }}>
          {left.map((l) => <button key={l.j.intent} onMouseEnter={() => setHot(l.j.intent)} onFocus={() => setHot(l.j.intent)} onBlur={() => setHot(null)} aria-label={`${name(l.j.intent)}: ${l.j.calls} calls, ${l.j.resolved} resolved, ${l.j.transferred} to a person, ${l.j.ended} ended early`}
            className={cx("absolute right-0 left-0 flex -translate-y-1/2 items-center justify-end gap-2 rounded text-right text-[13.5px] leading-tight transition-opacity", hot && hot !== l.j.intent && !bands.some((b) => b.from === l.j.intent && lit(b.from, b.to)) && "opacity-35")} style={{ top: l.top + (l.j.calls * u) / 2 }}><span>{name(l.j.intent)}</span><b className="w-5 shrink-0 font-semibold">{l.j.calls}</b></button>)}
        </div>
        <div className="relative" style={{ height: H }}>
          <svg viewBox={`0 0 100 ${H}`} preserveAspectRatio="none" className="size-full" aria-hidden>
            {bands.map((b, i) => <path key={b.id} d={b.d} fill={b.col} onMouseEnter={() => setHot(b.id)} className="flow-band" style={{ opacity: lit(b.from, b.to) ? (hot ? 0.78 : 0.5) : 0.1, animationDelay: `${i * 35}ms` }} />)}
          </svg>
          {left.map((l) => <i key={l.j.intent} aria-hidden className="absolute left-0 block w-[5px] rounded-sm bg-fg" style={{ top: l.top, height: Math.max(2, l.j.calls * u) }} />)}
          {right.map((r) => <i key={r.k} aria-hidden className="absolute right-0 block w-[5px] rounded-sm" style={{ top: r.top, height: Math.max(2, r.n * u), background: r.col }} />)}
          {tip && <div className="pointer-events-none absolute top-1/2 left-1/2 z-10 -translate-x-1/2 -translate-y-1/2 rounded-lg bg-ink px-3 py-2 text-[13px] whitespace-nowrap text-on-ink shadow-pop"><b className="font-semibold">{tip.n} call{tip.n === 1 ? "" : "s"}</b><p className="text-on-ink-2">{name(tip.from)} to {ENDS.find(([k]) => k === tip.to)![1].toLowerCase()}</p></div>}
        </div>
        <div className="relative" style={{ height: H }}>
          {right.map((r) => <button key={r.k} onMouseEnter={() => setHot(r.k)} onFocus={() => setHot(r.k)} onBlur={() => setHot(null)} className={cx("absolute left-0 -translate-y-1/2 rounded text-left text-[13.5px] leading-tight transition-opacity", hot && !bands.some((b) => b.to === r.k && lit(b.from, b.to)) && "opacity-35")} style={{ top: r.top + (r.n * u) / 2 }}><b className="block text-[22px] leading-none font-semibold">{r.n}</b>{r.t}</button>)}
        </div>
      </div>
    </div>
  );
}

/** Needs ordered by how often they didn't end well, with the effort they cost the caller. */
export function Friction({ journeys }: { journeys: Journey[] }) {
  const rows = [...journeys].sort((a, b) => (b.transferred + b.ended) / b.calls - (a.transferred + a.ended) / a.calls || b.calls - a.calls).slice(0, 8);
  if (!rows.length) return <p className="py-10 text-[14px] text-fg-3">No finished conversations in this period.</p>;
  return (
    <div className="overflow-x-auto"><table id="friction" className="w-full text-left text-[14px]">
      <thead><tr className="text-[12.5px] text-fg-3"><th className="pb-2 font-normal">Need</th><th className="pb-2 font-normal">How it ended</th><th className="pb-2 pl-3 text-right font-normal">Calls</th><th className="pb-2 pl-3 text-right font-normal">Turns</th><th className="pb-2 pl-3 text-right font-normal whitespace-nowrap">Asked again</th></tr></thead>
      <tbody>{rows.map((j) => (
        <tr key={j.intent} className="border-t border-line"><td className="py-2.5 pr-3 font-medium">{name(j.intent)}</td>
          <td className="w-[38%] min-w-[110px] py-2.5"><span className="flex h-2 gap-[2px]" role="img" aria-label={ENDS.map(([k, t]) => `${j[k]} ${t}`).join(", ")} title={ENDS.filter(([k]) => j[k]).map(([k, t]) => `${j[k]} ${t.toLowerCase()}`).join(", ")}>{ENDS.map(([k, , col]) => j[k] > 0 && <i key={k} className="block rounded-full" style={{ flex: j[k], background: col }} />)}</span></td>
          <td className="tnum py-2.5 pl-3 text-right">{j.calls}</td><td className="tnum py-2.5 pl-3 text-right">{j.avg_turns}</td><td className={cx("tnum py-2.5 pl-3 text-right", j.asked_again ? "font-semibold text-cards" : "text-fg-3")}>{j.asked_again}</td></tr>))}</tbody>
    </table></div>
  );
}

/** Real sentences she had no answer for: the to-do list for the knowledge files and the rules. */
export function Unanswered({ items, onOpen }: { items: any[]; onOpen: (id: string) => void }) {
  if (!items.length) return <p className="py-10 text-[14px] text-fg-3">She had an answer for everything in this period.</p>;
  return (
    <ul id="unanswered" className="divide-y divide-line">{items.map((u, i) => (
      <li key={i}><button onClick={() => onOpen(u.call_id)} className="group flex w-full items-center gap-3 py-2.5 text-left">
        <span className="min-w-0 flex-1"><span className="block truncate text-[14.5px] font-medium group-hover:text-brand">{u.text}</span><span className="block text-[12.5px] text-fg-3">{LANG[u.lang] ?? "Unknown language"}, {u.why}</span></span>
        <ArrowUpRight className="size-4 shrink-0 text-fg-3 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-brand" /></button></li>))}</ul>
  );
}

/** One whole split into named parts, with the numbers beside the names. */
export function Split({ parts }: { parts: [string, number, string][] }) {
  const all = parts.reduce((a, [, n]) => a + n, 0);
  return (
    <div>
      <div className="flex h-3 gap-[2px]">{all ? parts.filter(([, n]) => n).map(([t, n, col]) => <i key={t} title={`${t}: ${n}`} className="block rounded-full transition-[flex] duration-700" style={{ flex: n, background: col }} />) : <i className="block flex-1 rounded-full bg-muted" />}</div>
      <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-1.5 text-[13.5px]">{parts.map(([t, n, col]) => <div key={t} className="flex items-center gap-2"><i aria-hidden className="block size-2.5 rounded-[3px]" style={{ background: col }} /><dt className="text-fg-2">{t}</dt><dd className="font-semibold">{n}</dd></div>)}</dl>
    </div>
  );
}
