// Guided tour: dims the page, lights up one part at a time and says what it is for.
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { btn, cx } from "./ui";

const STEPS = [
  { sel: "#callers", title: "Choose who is calling", body: "Each person is a made-up customer with their own accounts, loans and cards. Krishna has one of everything, so start there. Try \"Unknown number\" later." },
  { sel: "#callBtn", title: "Start the call", body: "Vaani greets you in the language you last used. You can also skip this: click any suggested question and the call starts by itself." },
  { sel: "#composer", title: "Talk, type or use the keypad", body: "Click the microphone to speak (Chrome or Edge), or type. When Vaani needs to verify you, the keypad opens here. The digits she wants are shown under the caller list." },
  { sel: "#flow", title: "See how she reached the answer", body: "After every sentence this strip shows what she understood, whether the control layer allowed it, and which bank call or file the answer came from." },
  { sel: "#details", title: "Check the rules at work", body: "The steps fill in as you verify and confirm. Every decision is listed under Events, and anything she refused is marked in red." },
  { sel: "#mainnav", title: "Find your way around", body: "When Vaani passes a call to a person, it arrives on the Agent desk. The Dashboard keeps a record of each call. Docs explains how everything works, with diagrams and an API you can try." },
];

export default function Tour({ onClose }: { onClose: () => void }) {
  const [i, setI] = useState(0);
  const [box, setBox] = useState<DOMRect | null>(null);
  const card = useRef<HTMLDivElement>(null);
  const next = useRef<HTMLButtonElement>(null);
  const [pos, setPos] = useState({ left: 0, top: 0 });

  useLayoutEffect(() => {
    const el = document.querySelector(STEPS[i].sel);
    const place = () => {
      const r = el?.getBoundingClientRect();
      if (!r) return;
      setBox(r);
      const w = card.current?.offsetWidth ?? 340, h = card.current?.offsetHeight ?? 200, gap = 16;
      const clamp = (v: number, max: number) => Math.max(12, Math.min(v, max - 12));
      // first side with room: right, left, below, above
      const [left, top] = r.right + gap + w < innerWidth ? [r.right + gap, r.top] : r.left - gap - w > 0 ? [r.left - gap - w, r.top]
        : r.bottom + gap + h < innerHeight ? [r.left, r.bottom + gap] : [r.left, r.top - gap - h];
      setPos({ left: clamp(left, innerWidth - w), top: clamp(top, innerHeight - h) });
    };
    el?.scrollIntoView({ block: "nearest" });
    place();
    next.current?.focus();
    addEventListener("resize", place);
    return () => removeEventListener("resize", place);
  }, [i]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    addEventListener("keydown", onKey);
    return () => removeEventListener("keydown", onKey);
  }, [onClose]);

  const last = i === STEPS.length - 1;
  return (
    <div className="fixed inset-0 z-50" role="dialog" aria-modal="true" aria-label="Guided tour">
      {box && <div className="pointer-events-none absolute rounded-xl ring-2 ring-ember transition-all duration-300 ease-out"
        style={{ left: box.left - 4, top: box.top - 4, width: box.width + 8, height: box.height + 8, boxShadow: "0 0 0 9999px rgba(28,15,48,0.62)" }} />}
      <div ref={card} className="absolute w-[340px] max-w-[calc(100vw-24px)] rounded-xl bg-bg p-5 shadow-pop transition-all duration-300 ease-out" style={pos}>
        <h2 className="text-[19px] font-semibold">{STEPS[i].title}</h2>
        <p className="mt-1.5 text-[14px] leading-relaxed text-fg-2">{STEPS[i].body}</p>
        <div className="mt-4 flex items-center gap-2">
          <span className="flex gap-1.5" aria-label={`Step ${i + 1} of ${STEPS.length}`}>{STEPS.map((_, n) => <i key={n} className={cx("block size-1.5 rounded-full", n === i ? "bg-brand" : "bg-line-2")} />)}</span>
          <button onClick={() => (i ? setI(i - 1) : onClose())} className={cx(btn.ghost, "ml-auto")}>{i ? "Back" : "Skip tour"}</button>
          <button ref={next} onClick={() => (last ? onClose() : setI(i + 1))} className={btn.primary}>{last ? "Done" : "Next"}</button>
        </div>
      </div>
    </div>
  );
}
