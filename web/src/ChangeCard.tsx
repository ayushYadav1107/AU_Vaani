// Shows a finished change on the card itself: a lock snaps shut, or the changed switches flip.
// Only appears after the backend has read the new state back from the bank.
import { Check } from "lucide-react";
import { cx, type Ev } from "./ui";

export type Change = { card: "debit" | "credit"; last4: string; block?: "temporary" | "permanent"; now?: Record<string, string>; changed?: string[]; reference: string };
const USE: [string, string][] = [["atm", "ATM"], ["pos", "In shops"], ["ecom", "Online"]];

/** The change made in this turn, if the bank confirmed one. The last 4 digits are read from her reply ("6-9-8-1"). */
export function changeFrom(events: Ev[], reply: string): Change | null {
  const ran = events.find((e) => e.kind === "action" && e.status === "ok" && e.label.includes("executed")), checked = events.find((e) => e.kind === "action" && e.label.startsWith("Outcome verified"));
  if (!ran || !checked) return null;
  const d = ran.detail, base = { card: d.kind ?? "debit", last4: reply.match(/\d-\d-\d-\d/)?.[0].replace(/-/g, "") ?? "", reference: checked.detail.reference };
  return d.changes ? { ...base, now: d.result, changed: Object.keys(d.changes) } : { ...base, block: d.block_type };
}

export default function ChangeCard({ c }: { c: Change }) {
  const title = c.block === "permanent" ? "Permanently blocked" : c.block ? "Temporarily blocked" : "Card settings changed";
  return (
    <div className={cx("change-card my-3 ml-10 flex flex-wrap items-center gap-x-6 gap-y-4 rounded-2xl bg-[#e3f6ec] p-4", c.block && "is-block")} data-change={c.block ?? "settings"}>
      <div aria-hidden className={cx("plastic relative h-[124px] w-[200px] shrink-0 overflow-hidden rounded-xl p-3.5 text-white", c.card === "credit" ? "bg-[#1d3f7a]" : "bg-brand")}>
        <i className="absolute -top-10 -right-8 block size-32 rounded-full bg-white/10" /><i className="absolute -bottom-14 left-10 block size-32 rounded-full bg-white/[0.07]" />
        <p className="relative text-[12.5px] font-medium">{c.card === "credit" ? "Credit card" : "Debit card"}</p>
        <i className="relative mt-2.5 block h-[18px] w-6 rounded-[4px] bg-[#ffd27a]" />
        <p className="relative mt-4 font-mono text-[14px] tracking-[0.12em]">•••• {c.last4}</p>
        {c.block && (
          <svg viewBox="0 0 80 80" className="absolute inset-y-0 right-2.5 my-auto size-[72px]">
            <circle className="lock-ring" cx="40" cy="42" r="30" fill="none" stroke="#fff" strokeWidth="2.5" />
            <circle className="lock-disc" cx="40" cy="42" r="30" fill="#1c0f30" />
            <path className="lock-shackle" d="M31 40 v-7 a9 9 0 0 1 18 0 v7" fill="none" stroke="#fff" strokeWidth="4.5" strokeLinecap="round" />
            <rect className="lock-body" x="27" y="39" width="26" height="19" rx="4.5" fill="#fff" /><circle className="lock-body" cx="40" cy="48.500" r="2.800" fill="#1c0f30" />
          </svg>
        )}
      </div>
      <div className="min-w-[170px] flex-1">
        <p className="text-[16px] font-semibold text-fg">{title}</p>
        {c.now && (
          <ul className="mt-2 space-y-1.5">
            {USE.map(([k, name]) => { const on = c.now![k] === "Enabled", moved = c.changed!.includes(k); return (
              <li key={k} className="flex items-center gap-3 text-[14px]"><i aria-hidden className={cx("flip", on && "is-on", moved && "is-moved")} /><span className={moved ? "font-semibold text-fg" : "text-fg-2"}>{name} {on ? "on" : "off"}</span></li>
            ); })}
          </ul>
        )}
        <p className="change-seal mt-2 flex items-center gap-1.5 text-[13.5px] font-medium text-ok"><Check className="size-4" strokeWidth={2.6} />Checked with the bank</p>
        <p className="mt-0.5 font-mono text-[12.5px] text-fg-2">{c.reference}</p>
      </div>
    </div>
  );
}
