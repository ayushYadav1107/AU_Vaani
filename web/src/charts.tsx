// Two small charts drawn with plain SVG/HTML. Colours are the validated series tokens s1-s3 in index.css.
import { useRef, useState, type ReactNode } from "react";
import { cx } from "./ui";

export type CallRow = { call_id: string; started_at: number; outcome: string; verified: number; avg_turn_ms: number | null; turns: number; [k: string]: any };
const SERIES = [["resolved", "Resolved", "bg-s1"], ["transferred", "Transferred", "bg-s2"], ["ended", "Ended early", "bg-s3"]] as const;
const STEPS = [300, 900, 3600, 4 * 3600, 86400, 7 * 86400];  // bucket sizes in seconds

function Tip({ x, children }: { x: number; children: ReactNode }) {
  return <div className="pointer-events-none absolute -top-2 z-10 -translate-y-full rounded-lg bg-ink px-3 py-2 text-[12.5px] whitespace-nowrap text-on-ink shadow-pop"
    style={{ left: `${x}%`, transform: `translate(${x > 70 ? "-100%" : x < 30 ? "0" : "-50%"}, -100%)` }}>{children}</div>;
}

/** Finished calls per time slot, stacked by how they ended. Slot size adapts to the period covered. */
export function CallsOverTime({ calls }: { calls: CallRow[] }) {
  const [hover, setHover] = useState<number | null>(null);
  const rows = calls.filter((c) => c.outcome !== "in_progress");
  if (!rows.length) return <p className="py-16 text-center text-[14px] text-fg-3">No finished calls yet.</p>;
  const t = rows.map((c) => c.started_at), min = Math.min(...t), max = Math.max(...t);
  const step = STEPS.find((s) => (max - min) / s <= 13) ?? STEPS.at(-1)!;
  const tz = new Date().getTimezoneOffset() * 60;
  const slot = (s: number) => Math.floor((s - tz) / step);
  const lastSlot = slot(max), n = Math.max(8, Math.min(14, lastSlot - slot(min) + 1));
  const bins = Array.from({ length: n }, (_, i) => {
    const k = lastSlot - n + 1 + i, inBin = rows.filter((c) => slot(c.started_at) === k);
    const d = new Date((k * step + tz) * 1000);
    return { label: step >= 86400 ? d.toLocaleDateString([], { day: "numeric", month: "short" }) : d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      full: d.toLocaleString([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }), v: SERIES.map(([key]) => inBin.filter((c) => c.outcome === key).length) };
  });
  const top = Math.max(4, Math.ceil(Math.max(...bins.map((b) => b.v.reduce((a, x) => a + x, 0))) / 2) * 2);
  return (
    <div>
      <div className="mb-4 flex flex-wrap gap-x-5 gap-y-1 text-[13px] text-fg-2">{SERIES.map(([k, name, bg]) => <span key={k} className="flex items-center gap-2"><i className={cx("block size-2.5 rounded-[3px]", bg)} />{name}</span>)}</div>
      <div className="relative ml-7 h-44">
        {[0, 0.5, 1].map((f) => <div key={f} className="absolute inset-x-0 h-px bg-line" style={{ bottom: `${f * 100}%` }}><span className="tnum absolute -left-7 w-5 -translate-y-1/2 text-right text-[12px] text-fg-3">{top * f}</span></div>)}
        <div className="absolute inset-0 flex">
          {bins.map((b, i) => {
            const total = b.v.reduce((a, x) => a + x, 0);
            return (
              <div key={i} tabIndex={total ? 0 : -1} aria-label={`${b.full}: ${SERIES.map(([, name], j) => `${b.v[j]} ${name}`).join(", ")}`} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)} onFocus={() => setHover(i)} onBlur={() => setHover(null)}
                className={cx("flex h-full flex-1 flex-col-reverse items-center gap-[2px] rounded-md transition-opacity", hover !== null && hover !== i && "opacity-45")}>
                {SERIES.map(([k, , bg], j) => b.v[j] > 0 && <i key={k} className={cx("block w-full max-w-[24px] transition-[height] duration-700 ease-out", bg, j === b.v.findLastIndex((x) => x > 0) && "rounded-t-[4px]")} style={{ height: `${(100 * b.v[j]) / top}%` }} />)}
              </div>
            );
          })}
        </div>
        {hover !== null && <Tip x={((hover + 0.5) / n) * 100}><p className="mb-1 text-on-ink-2">{bins[hover].full}</p>{SERIES.map(([k, name, bg], j) => <p key={k} className="flex items-center gap-2"><i className={cx("block h-0.5 w-3", bg)} /><b className="tnum font-semibold">{bins[hover].v[j]}</b><span className="text-on-ink-2">{name}</span></p>)}</Tip>}
      </div>
      <div className="mt-2 ml-7 flex text-[12px] text-fg-3">{bins.map((b, i) => <span key={i} className="flex-1 text-center whitespace-nowrap">{(n - 1 - i) % (n > 10 ? 3 : 2) === 0 ? b.label : ""}</span>)}</div>
    </div>
  );
}

/** Average backend time per turn for the latest calls, oldest on the left. */
export function ReplyTime({ calls }: { calls: CallRow[] }) {
  const box = useRef<HTMLDivElement>(null);
  const [hover, setHover] = useState<number | null>(null);
  const rows = calls.filter((c) => c.avg_turn_ms).slice(0, 30).reverse();
  if (rows.length < 2) return <p className="py-16 text-center text-[14px] text-fg-3">Needs at least two finished calls.</p>;
  const top = Math.ceil(Math.max(...rows.map((c) => c.avg_turn_ms!)) / 100) * 100;
  const x = (i: number) => (100 * i) / (rows.length - 1), y = (v: number) => 100 - (100 * v) / top;
  const pts = rows.map((c, i) => `${x(i)},${y(c.avg_turn_ms!)}`).join(" ");
  const at = hover ?? rows.length - 1;
  return (
    <div>
      <p className="mb-4 text-[13px] text-fg-2">Milliseconds per turn, last {rows.length} calls. Latest: <b className="tnum font-semibold text-fg">{rows.at(-1)!.avg_turn_ms} ms</b></p>
      <div ref={box} className="relative ml-9 h-44" onMouseLeave={() => setHover(null)}
        onMouseMove={(e) => { const r = box.current!.getBoundingClientRect(); setHover(Math.max(0, Math.min(rows.length - 1, Math.round(((e.clientX - r.left) / r.width) * (rows.length - 1))))); }}>
        {[0, 0.5, 1].map((f) => <div key={f} className="absolute inset-x-0 h-px bg-line" style={{ bottom: `${f * 100}%` }}><span className="tnum absolute -left-9 w-7 -translate-y-1/2 text-right text-[12px] text-fg-3">{top * f}</span></div>)}
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 size-full overflow-visible" role="img" aria-label={`Average backend time per turn over the last ${rows.length} calls`}>
          <polygon points={`0,100 ${pts} 100,100`} className="fill-s1/10" />
          <polyline points={pts} fill="none" className="stroke-s1" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
        </svg>
        {hover !== null && <div className="absolute inset-y-0 w-px bg-line-2" style={{ left: `${x(at)}%` }} />}
        <i className="absolute block size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-s1 ring-2 ring-bg" style={{ left: `${x(at)}%`, top: `${y(rows[at].avg_turn_ms!)}%` }} />
        {hover !== null && <Tip x={x(at)}><b className="tnum font-semibold">{rows[at].avg_turn_ms} ms</b><p className="text-on-ink-2">{new Date(rows[at].started_at * 1000).toLocaleString([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}, {rows[at].turns} turns</p></Tip>}
      </div>
      <div className="mt-2 ml-9 flex justify-between text-[12px] text-fg-3"><span>Older</span><span>Latest</span></div>
    </div>
  );
}
