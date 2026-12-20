// What the caller walks away with: a slip that says what was done, what was looked at, what was refused and what was never kept.
// Built only from the events and the state the backend returned for this call.
import { useState, type ReactNode } from "react";
import { Check, Copy, Printer } from "lucide-react";
import { btn, cx, LANG, type Ev } from "./ui";

export type Slip = { id: string; at: string; length: string; caller: string; languages: string[]; did: string[]; looked: string[]; sources: string[]; refused: string[]; notKept: string[]; passedTo?: string };

const LOOKED: Record<string, string> = {
  get_accounts: "Account types and balances", get_fd: "Fixed deposit amount, rate and maturity date", get_loan: "EMI, due date and loan balance", get_credit_card: "Credit card dues and limit",
  get_debit_card: "Debit card status and settings", get_transactions: "Recent transactions", get_summary: "Totals across your products",
};
const REFUSED: Record<string, string> = {
  "Prompt-injection attempt": "An attempt to change Vaani's rules", "Request for another person's data": "A request for somebody else's data", "PIN/OTP/CVV spoken": "A PIN, OTP or CVV said out loud",
  "Digits spoken instead of keypad": "Digits said instead of typed", "Asked for the digits that prove identity": "A request to read out your Customer ID",
};
/** Keeps a reference number on one line. */
const unbroken = (x: string) => x.split(/(SIM-\w+)/).map((part, i) => (i % 2 ? <span key={i} className="whitespace-nowrap">{part}</span> : part));
const uniq = (x: string[]) => [...new Set(x)];

export function makeSlip(o: { id: string; events: Ev[]; done: string[]; languages: string[]; caller: string; seconds: number; at: Date; dept?: string }): Slip {
  const of = (kind: string, status?: string) => o.events.filter((e) => e.kind === kind && (!status || e.status === status));
  return {
    id: o.id, at: o.at.toLocaleString([], { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }),
    length: o.seconds < 60 ? `${o.seconds} s` : `${Math.floor(o.seconds / 60)} min ${o.seconds % 60} s`, caller: o.caller, languages: uniq(o.languages).map((l) => LANG[l] ?? l),
    did: uniq(o.done), looked: uniq(of("tool", "ok").map((e) => LOOKED[e.label.split(" ")[0]] ?? e.label)),
    sources: uniq(of("kb", "ok").filter((e) => e.detail.file).map((e) => `${e.detail.file}: ${e.detail.section}`)),
    refused: uniq(of("control", "blocked").map((e) => e.label.replace(/^Blocked: /, "").split(":")[0]).map((x) => REFUSED[x] ?? x)),
    notKept: [...(of("dtmf").length ? ["The digits you typed on the keypad"] : []), ...(of("redaction").length ? ["The PIN, OTP or digits you said"] : []), "Any recording of your voice"],
    passedTo: o.dept,
  };
}

const asText = (s: Slip) => [`AU Vaani call receipt ${s.id}`, `${s.at}, ${s.length}, from ${s.caller}, in ${s.languages.join(", ") || "no language"}`, "",
  ...([["What Vaani did", s.did], ["What she looked at", s.looked], ["Answers came from", s.sources], ["What she refused", s.refused], ["Never stored", s.notKept], ["Passed on to", s.passedTo ? [s.passedTo] : []]] as [string, string[]][])
    .filter(([, l]) => l.length).flatMap(([t, l]) => [t, ...l.map((x) => `  - ${x}`)]), "", "Prototype. Simulated bank, made-up customers."].join("\n");

function Part({ title, items, none, mark }: { title: string; items: string[]; none?: string; mark?: string }) {
  if (!items.length && !none) return null;
  return (
    <div className="border-t border-dashed border-line-2 py-3">
      <p className="text-[12.5px] text-fg-3">{title}</p>
      {items.length ? <ul className="mt-0.5 space-y-0.5">{items.map((x) => <li key={x} className={cx("text-[14px] leading-snug font-medium", mark)}>{unbroken(x)}</li>)}</ul> : <p className="mt-0.5 text-[14px] text-fg-2">{none}</p>}
    </div>
  );
}

/** The paper itself. `children` go underneath and are left out when printing. */
export function Paper({ slip, children }: { slip: Slip; children?: ReactNode }) {
  return (
    <div className="receipt-slot mx-auto w-full max-w-[400px]">
      <div className="receipt" data-receipt>
        <div className="flex items-baseline justify-between gap-3 pb-1"><p className="font-display text-[21px] font-bold">Call receipt</p><p className="font-mono text-[12px] text-fg-3">{slip.id}</p></div>
        <p className="pb-3 text-[13px] leading-relaxed text-fg-2">{slip.at}, {slip.length}<br />From {slip.caller}{slip.languages.length > 0 && <>, in {slip.languages.join(" and ")}</>}</p>
        <Part title="What Vaani did" items={slip.did} none="Nothing was changed or shared" />
        <Part title="What she looked at" items={slip.looked} none="None of your bank data" />
        <Part title="Answers came from" items={slip.sources} />
        <Part title="What she refused" items={slip.refused} mark="text-bad" />
        <Part title="Never stored" items={slip.notKept} />
        <Part title="Passed on to" items={slip.passedTo ? [slip.passedTo] : []} />
        <p className="border-t border-dashed border-line-2 pt-3 text-[12px] leading-snug text-fg-3">AU Vaani prototype. Simulated bank, made-up customers.</p>
      </div>
      {children}
    </div>
  );
}

/** Receipt at the end of a call, with ways to keep it. */
export default function Receipt({ slip, onAgain }: { slip: Slip; onAgain: () => void }) {
  const [copied, setCopied] = useState(false);
  const copy = () => navigator.clipboard.writeText(asText(slip)).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1800); }).catch(() => {});
  return (
    <div id="receipt" className="mt-5 mb-2 animate-in rounded-2xl bg-products-2 px-4 pt-8 pb-6">
      <Paper slip={slip}>
        <div className="mt-4 flex flex-wrap justify-center gap-2">
          <button onClick={() => print()} className={btn.secondary}><Printer className="size-4" />Print or save</button>
          <button onClick={copy} className={btn.secondary}>{copied ? <Check className="size-4 text-ok" /> : <Copy className="size-4" />}{copied ? "Copied" : "Copy"}</button>
          <a href={`/dashboard?call=${slip.id}`} className={btn.primary}>See the audit trail</a>
        </div>
        <p className="mt-3 text-center"><button onClick={onAgain} className="text-[13.5px] font-medium text-brand hover:underline">Ask something else</button></p>
      </Paper>
    </div>
  );
}
