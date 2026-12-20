// "What you can ask": pick a topic and a language, then click a question to say it on a call.
import { useState, type FormEvent } from "react";
import { ArrowRight, Keyboard } from "lucide-react";
import { btn, cx, Segmented } from "./ui";
import { GROUPS, LANGS, PROMPTS, type Lang } from "./prompts";

export default function Ask({ onAsk, compact }: { onAsk: (say: string) => void; compact?: boolean }) {
  const [group, setGroup] = useState("money");
  const [lang, setLang] = useState<Lang>("en");
  const [own, setOwn] = useState("");
  const g = GROUPS.find((x) => x.id === group)!;
  const submit = (e: FormEvent) => { e.preventDefault(); if (own.trim()) onAsk(own.trim()); };

  const topics = (
    <div role="group" aria-label="Topic" className={cx("flex gap-1", compact ? "flex-wrap" : "flex-wrap lg:flex-col")}>
      {GROUPS.map((x) => (
        <button key={x.id} aria-pressed={x.id === group} onClick={() => setGroup(x.id)}
          className={cx("rounded-lg text-left transition-colors", compact ? "px-2.5 py-1.5 text-[13px]" : "px-4 py-3.5 font-display text-[17px] lg:text-[21px]",
            x.id === group ? "bg-brand-2 font-semibold text-brand" : "text-fg-2 hover:bg-muted hover:text-fg")}><span className={cx("block", !compact && "trim")}>{x.title}</span></button>
      ))}
    </div>
  );

  return (
    <div className={cx(!compact && "grid gap-x-12 gap-y-6 lg:grid-cols-[260px_minmax(0,1fr)]")}>
      {!compact && topics}
      <div className="min-w-0">
        <div className={cx("flex flex-wrap items-center justify-between gap-3", compact ? "mb-3" : "mb-4")}>
          {compact ? topics : <p className="text-[15px] text-fg-2">{g.note}</p>}
          <Segmented label="Language of the questions" value={lang} options={LANGS} onChange={setLang} />
        </div>
        {compact && <p className="mb-2 text-[13px] text-fg-3">{g.note}</p>}
        <ul className="divide-y divide-line border-y border-line">
          {PROMPTS.filter((p) => p.group === group).map((p) => (
            <li key={p.id}>
              <button data-ask={p.id} onClick={() => onAsk(p.say[lang])}
                className={cx("group flex w-full items-center gap-4 text-left transition-colors hover:bg-subtle", compact ? "px-2 py-2.5" : "px-3 py-3.5")}>
                <span className="min-w-0 flex-1">
                  <span lang={lang === "hi" ? "hi" : undefined} className={cx("block text-fg", compact ? "text-[14.5px] font-medium" : "font-display text-[20px] leading-snug font-medium")}>{p.say[lang]}</span>
                  <span className="mt-0.5 block text-[13px] text-fg-3">{p.title}. {p.shows}.</span>
                </span>
                {p.verify && <span title="Vaani will ask for 4 digits on the keypad" className="hidden shrink-0 items-center gap-1.5 text-[12.5px] text-fg-3 sm:flex"><Keyboard className="size-4" strokeWidth={1.7} />keypad check</span>}
                <span className="flex shrink-0 items-center gap-1 text-[13px] font-medium text-brand">Ask<ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" /></span>
              </button>
            </li>
          ))}
        </ul>
        {!compact && (
          <form onSubmit={submit} className="mt-5 flex gap-2">
            <input value={own} onChange={(e) => setOwn(e.target.value)} aria-label="Your own question" placeholder="Or type your own question, in any of the three languages"
              className="h-11 min-w-0 flex-1 rounded-lg border border-line-2 px-4 text-[15px] placeholder:text-fg-3 focus:border-brand focus:outline-none" />
            <button className={cx(btn.primary, "h-11 px-5")} disabled={!own.trim()}>Ask Vaani</button>
          </form>
        )}
      </div>
    </div>
  );
}
