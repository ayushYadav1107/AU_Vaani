// "What you can ask": pick a topic and a language, then click a question to say it on a call.
import { useState, type FormEvent } from "react";
import { ArrowRight, CreditCard, Headphones, Keyboard, Landmark, Percent, ShieldAlert, type LucideIcon } from "lucide-react";
import { btn, cx, Segmented } from "./ui";
import { GROUPS, LANGS, PROMPTS, TOPIC, type Lang } from "./prompts";

const ICON: Record<string, LucideIcon> = { money: Landmark, cards: CreditCard, products: Percent, people: Headphones, safety: ShieldAlert };

export default function Ask({ onAsk, compact }: { onAsk: (say: string) => void; compact?: boolean }) {
  const [group, setGroup] = useState("money");
  const [lang, setLang] = useState<Lang>("en");
  const [own, setOwn] = useState("");
  const g = GROUPS.find((x) => x.id === group)!;
  const submit = (e: FormEvent) => { e.preventDefault(); if (own.trim()) onAsk(own.trim()); };

  const topics = (
    <div role="group" aria-label="Topic" className={cx("flex gap-1", compact ? "flex-wrap" : "flex-wrap lg:flex-col")}>
      {GROUPS.map((x) => { const Icon = ICON[x.id], t = TOPIC[x.id]; return (
        <button key={x.id} aria-pressed={x.id === group} onClick={() => setGroup(x.id)}
          className={cx("rounded-lg text-left transition-colors", compact ? "px-2.5 py-1.5 text-[13px]" : "px-2.5 py-2 pr-4 text-[15.5px] font-medium whitespace-nowrap",
            "group/t flex items-center active:scale-[0.97]", compact ? "gap-2" : "gap-3", x.id === group ? cx(t.soft, t.text, "font-semibold") : "text-fg-2 hover:bg-muted hover:text-fg")}>
          <span className={cx("grid shrink-0 place-items-center rounded-lg transition-transform duration-300 group-hover/t:-rotate-6 group-hover/t:scale-110", compact ? "size-6" : "size-10", x.id === group ? cx(t.solid, "text-white") : cx(t.soft, t.text))}><Icon className={compact ? "size-3.5" : "size-5"} strokeWidth={2} /></span>
          <span>{x.title}</span></button>
      ); })}
    </div>
  );

  return (
    <div className={cx(!compact && "grid gap-x-12 gap-y-6 lg:grid-cols-[290px_minmax(0,1fr)]")}>
      {!compact && topics}
      <div className="min-w-0">
        <div className={cx("flex flex-wrap items-center justify-between gap-3", compact ? "mb-3" : "mb-4")}>
          {compact ? topics : <p className="text-[15px] text-fg-2">{g.note}</p>}
          <Segmented label="Language of the questions" value={lang} options={LANGS} onChange={setLang} />
        </div>
        {compact && <p className="mb-2 text-[13px] text-fg-3">{g.note}</p>}
        <ul key={group + lang} className="divide-y divide-line border-y border-line">
          {PROMPTS.filter((p) => p.group === group).map((p, i) => (
            <li key={p.id} className="animate-in" style={{ animationDelay: `${i * 45}ms` }}>
              <button data-ask={p.id} onClick={() => onAsk(p.say[lang])}
                className={cx("group flex w-full items-center gap-4 text-left transition-colors hover:bg-subtle", compact ? "px-2 py-2.5" : "px-3 py-3.5")}>
                <span className="min-w-0 flex-1">
                  <span lang={lang === "hinglish" ? undefined : lang} className={cx("block font-semibold text-fg", compact ? "text-[14.5px]" : "text-[16.5px] leading-snug tracking-[-0.005em]")}>{p.say[lang]}</span>
                  <span className="mt-0.5 block text-[13.5px] text-fg-3">{p.shows}</span>
                </span>
                {p.verify && <span title="Vaani will ask for 4 digits on the keypad" className="hidden shrink-0 items-center gap-1.5 text-[12.5px] text-fg-3 sm:flex"><Keyboard className="size-4" strokeWidth={1.7} />keypad check</span>}
                <span className={cx("flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1.5 text-[13px] font-medium transition-colors", TOPIC[group].soft, TOPIC[group].text)}>Ask<ArrowRight className="size-4 transition-transform group-hover:translate-x-1" /></span>
              </button>
            </li>
          ))}
        </ul>
        {!compact && (
          <form onSubmit={submit} className="mt-5 flex gap-2">
            <input value={own} onChange={(e) => setOwn(e.target.value)} aria-label="Your own question" placeholder="Or type your own question, in any of the five languages"
              className="h-11 min-w-0 flex-1 rounded-lg border border-line-2 px-4 text-[15px] placeholder:text-fg-3 focus:border-brand focus:outline-none" />
            <button className={cx(btn.primary, "h-11 px-5")} disabled={!own.trim()}>Ask Vaani</button>
          </form>
        )}
      </div>
    </div>
  );
}
