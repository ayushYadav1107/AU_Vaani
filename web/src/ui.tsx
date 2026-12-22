import { useState, type ReactNode } from "react";
import { BarChart3, BookOpen, ChevronRight, Headphones, House, Phone, PhoneCall, ShieldAlert } from "lucide-react";

// ---------------------------------------------------------------- API + shared types
export async function api<T = any>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(path, body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export type Ev = { kind: string; label: string; status: string; detail: Record<string, any>; t_ms: number };
export const INTENT: Record<string, string> = {
  balance: "Balance", kb: "Product question", fd: "Fixed deposit", loan_emi: "Loan EMI", credit_card: "Credit card dues", txn_history: "Recent transactions",
  summary: "Account summary", card_block: "Block a card", card_controls: "Card controls", dispute: "Dispute or fraud", human_agent: "Wants a person", payment: "Send money", unknown: "Not understood",
  affirm: "Yes", deny: "No", greet: "Greeting", goodbye: "Goodbye", repeat: "Say it again", slower: "Speak slower", faster: "Speak faster", hold: "Wait a moment", language: "Change language", detail: "Specific question", LLM: "Understood by the LLM",
};
/** "card_block / details · confidence 0.90" -> "Block a card" */
export const intentName = (label: string) => { const key = label.split(" ")[0]; return INTENT[key] ?? key; };
export const LANG: Record<string, string> = { en: "English", hi: "Hindi", hinglish: "Hinglish", gu: "Gujarati", raj: "Rajasthani" };
export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(" ");
export const initials = (name: string) => name.split(/\s+/).map((w) => w[0]).slice(0, 2).join("").toUpperCase();

// ---------------------------------------------------------------- primitives
export type Tone = "ok" | "warn" | "bad" | "info" | "live" | "neutral";
const DOT: Record<Tone, string> = { ok: "bg-ok", warn: "bg-warn", bad: "bg-bad", info: "bg-info", live: "bg-live", neutral: "bg-fg-3" };
const TEXT: Record<Tone, string> = { ok: "text-ok", warn: "text-warn", bad: "text-bad", info: "text-info", live: "text-live", neutral: "text-fg-2" };

/** Status as a dot + text, never a coloured pill. */
export function Status({ tone = "neutral", children, id, pulse, plain }: { tone?: Tone; children: ReactNode; id?: string; pulse?: boolean; plain?: boolean }) {
  return (
    <span id={id} className={cx("inline-flex items-center gap-1.5 text-[13px] whitespace-nowrap", plain ? "text-fg-2" : cx("font-medium", TEXT[tone]))}>
      <span className="relative flex size-1.5">
        {pulse && <span className={cx("absolute inline-flex size-full animate-ping rounded-full opacity-60", DOT[tone])} />}
        <span className={cx("relative inline-flex size-1.5 rounded-full", DOT[tone])} />
      </span>
      {children}
    </span>
  );
}

export function Kbd({ children }: { children: ReactNode }) {
  return <kbd className="inline-grid h-[18px] min-w-[18px] place-items-center rounded border border-line-2 bg-bg px-1 font-mono text-[10.5px] text-fg-3 shadow-[0_1px_0_var(--color-line-2)]">{children}</kbd>;
}

export function Avatar({ label, dark, size = 28 }: { label: string; dark?: boolean; size?: number }) {
  return (
    <span style={{ width: size, height: size, fontSize: size * 0.38 }}
      className={cx("grid shrink-0 place-items-center rounded-full font-medium", dark ? "bg-brand text-white" : "bg-muted text-fg-2 ring-1 ring-line ring-inset")}>{label}</span>
  );
}

/** Collapsible sidebar section, as in support-inbox detail panes. */
export function Section({ title, aside, children, defaultOpen = true }: { title: string; aside?: ReactNode; children: ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <section className="border-b border-line">
      <div className="flex h-11 items-center gap-2 px-4">
        <button onClick={() => setOpen((o) => !o)} className="-ml-1 flex items-center gap-1 rounded px-1 py-0.5 text-[13px] font-medium text-fg hover:bg-muted">
          <ChevronRight className={cx("size-3.5 text-fg-3 transition-transform duration-200", open && "rotate-90")} />{title}
        </button>
        <div className="ml-auto flex items-center gap-2">{aside}</div>
      </div>
      <div className="reveal" data-open={open}><div><div className="px-4 pb-4">{children}</div></div></div>
    </section>
  );
}

/** Label / value row (property list). */
export function Prop({ label, children, id, mono }: { label: string; children: ReactNode; id?: string; mono?: boolean }) {
  return (
    <div className="flex min-h-8 items-center gap-3 text-[13px]">
      <span className="w-24 shrink-0 text-fg-3">{label}</span>
      <span id={id} className={cx("min-w-0 truncate text-fg", mono && "tnum font-mono text-[12px]")}>{children}</span>
    </div>
  );
}

export const btn = {
  primary: "inline-flex h-9 items-center justify-center gap-2 rounded-lg bg-brand px-3.5 text-[13.5px] font-medium whitespace-nowrap text-white transition-colors hover:bg-brand/90 disabled:opacity-40",
  call: "inline-flex h-9 items-center justify-center gap-2 rounded-lg bg-call px-3.5 text-[13.5px] font-medium whitespace-nowrap text-white transition-colors hover:bg-call/90 disabled:opacity-40",
  secondary: "inline-flex h-9 items-center justify-center gap-2 rounded-lg border border-line-2 bg-bg px-3.5 text-[13.5px] font-medium whitespace-nowrap text-fg transition-colors hover:bg-muted disabled:opacity-40",
  ghost: "inline-flex h-8 items-center justify-center gap-1.5 rounded-lg px-2 text-[13px] font-medium whitespace-nowrap text-fg-2 transition-colors hover:bg-muted hover:text-fg disabled:opacity-40",
  danger: "inline-flex h-9 items-center justify-center gap-2 rounded-lg bg-bad px-3.5 text-[13.5px] font-medium whitespace-nowrap text-white transition-colors hover:bg-bad/90",
};

/** Pick one of a few options (language, code sample, filter). */
export function Segmented<T extends string>({ value, options, onChange, label }: { value: T; options: [T, string][]; onChange: (v: T) => void; label: string }) {
  return (
    <div role="group" aria-label={label} className="inline-flex rounded-lg bg-muted p-0.5">
      {options.map(([v, text]) => (
        <button key={v} aria-pressed={v === value} onClick={() => onChange(v)}
          className={cx("h-7 rounded-md px-3 text-[13px] whitespace-nowrap transition-colors", v === value ? "bg-bg font-medium text-fg shadow-[0_1px_2px_rgba(28,15,48,0.14)]" : "text-fg-2 hover:text-fg")}>{text}</button>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------- navigation
function Logo() {
  return (
    <span className="grid size-7 place-items-center rounded-lg bg-brand">
      <span className="flex items-center gap-[2.5px]">{[6, 11, 16, 8].map((h, i) => <i key={i} className={cx("block w-[2.5px] rounded-full", i === 2 ? "bg-ember" : "bg-white")} style={{ height: h }} />)}</span>
    </span>
  );
}

const NAV: { href: string; label: string; icon: typeof House; wide?: boolean }[] = [
  { href: "/", label: "Home", icon: House },
  { href: "/call", label: "Live call", icon: PhoneCall },
  { href: "/desk", label: "Agent desk", icon: Headphones },
  { href: "/dashboard", label: "Dashboard", icon: BarChart3 },
  { href: "/attack-test", label: "Attack test", icon: ShieldAlert, wide: true },
  { href: "/docs", label: "Docs", icon: BookOpen },
];

/** The same bar on every page, so a new visitor always knows where they are and how to get back. */
export function Nav({ active }: { active: string }) {
  return (
    <header className="site-nav sticky top-0 z-30 flex h-14 shrink-0 items-center gap-2 border-b border-ink-line bg-ink px-3 text-on-ink sm:gap-6 sm:px-5">
      <a href="/" className="flex items-center gap-2.5 rounded-md" aria-label="AU Vaani home">
        <Logo /><span className="hidden trim font-display text-[18px] font-semibold sm:block">AU Vaani</span>
      </a>
      <nav id="mainnav" aria-label="Main" className="flex h-full items-stretch">
        {NAV.map(({ href, label, icon: Icon, wide }) => (
          <a key={href} href={href} aria-label={label} aria-current={active === href ? "page" : undefined}
            className={cx("relative flex-col items-center justify-center gap-1 px-1.5 text-[11px] leading-none whitespace-nowrap transition-colors sm:px-2 md:flex-row", wide ? "hidden md:flex" : "flex", "md:gap-2 md:px-3 md:text-[14px]",
              active === href ? "font-medium text-white after:absolute after:inset-x-2 md:after:inset-x-3 after:bottom-0 after:h-[3px] after:rounded-t after:bg-ember" : "text-on-ink-2 hover:text-white")}>
            <Icon className="size-4" strokeWidth={1.8} /><span>{label}</span>
          </a>
        ))}
      </nav>
      <div className="ml-auto flex items-center gap-4">
        <span className="hidden text-[12.5px] text-on-ink-2 xl:inline">Prototype. Simulated bank, synthetic customers.</span>
        {active !== "/call" && <a href="/call" className={btn.call}><Phone className="size-4" /><span className="sr-only sm:not-sr-only">Start a call</span></a>}
      </div>
    </header>
  );
}

/** Full-height app page: navigation, a title row with actions, then the page's own panes. */
export function Shell({ active, title, sub, actions, children }: { active: string; title: ReactNode; sub?: ReactNode; actions?: ReactNode; children: ReactNode }) {
  return (
    <div className="flex h-screen flex-col overflow-hidden">
      <Nav active={active} />
      <div className="flex min-h-14 shrink-0 flex-wrap items-center gap-x-3 gap-y-2 border-b border-line px-4 py-2 sm:px-5">
        <h1 className="trim text-[19px] font-semibold">{title}</h1>
        {sub && <span className="truncate text-[13px] text-fg-3">{sub}</span>}
        <div className="ml-auto flex items-center gap-2.5">{actions}</div>
      </div>
      {children}
    </div>
  );
}
