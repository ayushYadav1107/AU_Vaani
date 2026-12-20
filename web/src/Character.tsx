// Vaani herself: a speech bubble with a headset, drawn in SVG so she can react to what is really happening on the call.
import { useEffect, useRef, useState, type ReactNode } from "react";
import { cx } from "./ui";

export type Mood = "idle" | "ringing" | "listening" | "thinking" | "speaking" | "keypad" | "refused" | "happy" | "transfer" | "reading" | "languages" | "search" | "asleep";

const BODY = "#6b3fc0", BODY_DARK = "#4b2490", FACE = "#f6f0ff", EAR = "#ff8a3d";

/** Props she holds or that float around her, by mood. */
const EXTRA: Partial<Record<Mood, ReactNode>> = {
  thinking: <g className="v-dots" fill="#ffc24b"><circle cx="150" cy="38" r="6" /><circle cx="168" cy="28" r="8" /><circle cx="188" cy="16" r="10" /></g>,
  refused: <g className="v-pop"><path d="M152 104 l28 -10 28 10 v24 c0 20 -14 32 -28 38 -14 -6 -28 -18 -28 -38z" fill="#e5484d" stroke="#fff" strokeWidth="5" /><path d="M171 118 l18 18 m0 -18 l-18 18" stroke="#fff" strokeWidth="7" strokeLinecap="round" /></g>,
  happy: <><g className="v-pop"><circle cx="178" cy="128" r="25" fill="#1a9d63" stroke="#fff" strokeWidth="5" /><path d="M166 128 l9 10 16 -19" fill="none" stroke="#fff" strokeWidth="7" strokeLinecap="round" strokeLinejoin="round" /></g>
    <g className="v-twinkle" fill="#ffc24b"><path d="M30 44 l5 11 11 5 -11 5 -5 11 -5 -11 -11 -5 11 -5z" /><path d="M178 34 l4 9 9 4 -9 4 -4 9 -4 -9 -9 -4 9 -4z" /></g></>,
  keypad: <g className="v-pop"><rect x="146" y="92" width="56" height="70" rx="12" fill="#1c0f30" stroke="#fff" strokeWidth="5" />{[0, 1, 2].flatMap((y) => [0, 1, 2].map((x) => <circle key={`${x}${y}`} cx={160 + x * 14} cy={110 + y * 17} r="4.6" fill={y === 1 && x === 1 ? "#ffc24b" : "#b9abd3"} />))}</g>,
  transfer: <g className="v-wave" style={{ transformOrigin: "150px 140px" }}><path d="M164 138 q26 -8 32 -38" stroke={BODY_DARK} strokeWidth="13" fill="none" strokeLinecap="round" /><circle cx="198" cy="90" r="15" fill={BODY} stroke="#fff" strokeWidth="5" /></g>,
  reading: <g className="v-pop"><path d="M128 124 q18 -10 34 2 q16 -12 34 -2 v36 q-18 -8 -34 4 q-16 -12 -34 -4z" fill="#fff" stroke="#0f8f86" strokeWidth="5" strokeLinejoin="round" /><path d="M162 127 v36 M137 134 q10 -4 17 1 M137 146 q10 -4 17 1 M171 135 q8 -5 16 -1 M171 147 q8 -5 16 -1" stroke="#0f8f86" strokeWidth="3.4" fill="none" strokeLinecap="round" /></g>,
  languages: <g fontFamily="var(--font-display)" fontWeight="700" textAnchor="middle"><g className="v-float"><circle cx="26" cy="40" r="21" fill="#0f8f86" /><text x="26" y="49" fontSize="24" fill="#fff">A</text></g><g className="v-float" style={{ animationDelay: "-1s" }}><circle cx="184" cy="30" r="22" fill="#d6336c" /><text x="184" y="40" fontSize="24" fill="#fff">अ</text></g><g className="v-float" style={{ animationDelay: "-2s" }}><circle cx="186" cy="132" r="21" fill="#e8730c" /><text x="186" y="141" fontSize="23" fill="#fff">અ</text></g></g>,
  search: <g className="v-pop"><circle cx="168" cy="118" r="23" fill="#dff1ff" stroke="#1c0f30" strokeWidth="7" /><path d="M185 136 l18 19" stroke="#1c0f30" strokeWidth="10" strokeLinecap="round" /><path d="M157 114 h22 M157 124 h14" stroke="#2f6fd6" strokeWidth="4" strokeLinecap="round" /></g>,
  asleep: <g className="v-dots" fill="#b9abd3" fontFamily="var(--font-display)" fontWeight="700"><text x="146" y="46" fontSize="20">z</text><text x="162" y="32" fontSize="26">z</text></g>,
};

function Mouth({ mood }: { mood: Mood }) {
  if (mood === "speaking") return <ellipse className="v-talk" cx="100" cy="119" rx="13" ry="10" fill="#1c0f30" />;
  if (mood === "listening" || mood === "ringing") return <ellipse cx="100" cy="118" rx="6.5" ry="7.5" fill="#1c0f30" />;
  if (mood === "thinking") return <path d="M91 119 q9 -5 18 1" stroke="#1c0f30" strokeWidth="5" fill="none" strokeLinecap="round" />;
  if (mood === "refused") return <path d="M89 120 h22" stroke="#1c0f30" strokeWidth="5.5" strokeLinecap="round" />;
  if (mood === "happy" || mood === "languages") return <path d="M83 111 q17 22 34 0 z" fill="#1c0f30" stroke="#1c0f30" strokeWidth="4" strokeLinejoin="round" />;
  return <path d="M87 114 q13 12 26 0" stroke="#1c0f30" strokeWidth="5.5" fill="none" strokeLinecap="round" />;
}

export default function Vaani({ mood = "idle", size = 160, level, follow, className }: { mood?: Mood; size?: number; level?: () => number; follow?: boolean; className?: string }) {
  const svg = useRef<SVGSVGElement>(null);
  // Eyes follow the pointer, rings follow the real microphone level. Written straight to the element, so nothing re-renders.
  useEffect(() => {
    if (!follow) return;
    const move = (e: PointerEvent) => {
      const r = svg.current!.getBoundingClientRect(), dx = e.clientX - (r.x + r.width / 2), dy = e.clientY - (r.y + r.height / 2), d = Math.hypot(dx, dy) || 1;
      svg.current!.style.setProperty("--ex", `${(dx / d) * Math.min(5, d / 40)}px`); svg.current!.style.setProperty("--ey", `${(dy / d) * Math.min(4, d / 40)}px`);
    };
    addEventListener("pointermove", move, { passive: true });
    return () => removeEventListener("pointermove", move);
  }, [follow]);
  useEffect(() => {
    if (!level || mood !== "listening") return;
    let raf = 0, v = 0;
    const tick = () => { v += (level() - v) * 0.3; svg.current?.style.setProperty("--lv", v.toFixed(3)); raf = requestAnimationFrame(tick); };
    tick();
    return () => cancelAnimationFrame(raf);
  }, [level, mood]);
  const closed = mood === "happy" || mood === "asleep";
  return (
    <svg ref={svg} viewBox="-6 -6 224 200" width={size} height={size * 0.893} aria-hidden className={cx("vaani shrink-0 overflow-visible", `is-${mood}`, className)}>
      {(mood === "listening" || mood === "ringing") && <g className="v-rings" fill="none" stroke={mood === "ringing" ? EAR : "#0f8f86"} strokeWidth="4"><circle cx="100" cy="88" r="84" /><circle cx="100" cy="88" r="84" /></g>}
      <ellipse className="v-shadow" cx="98" cy="187" rx="46" ry="5.5" fill="#1c0f30" opacity=".16" />
      <g className="v-body">
        <path d="M100 14 c44 0 74 30 74 74 s-30 74 -74 74 c-10 0 -19 -1.6 -27 -4.6 l-27 15 c-4 2 -8 -1.4 -6.8 -5.6 l7.6 -25 c-13 -13 -20.8 -31 -20.8 -53.8 c0 -44 30 -74 74 -74z" fill={BODY} />
        <path d="M46.8 172.400 l27 -15 c8 3 16.200 4.600 26.200 4.600 c38 0 66 -22 72.600 -56 c-12 26 -38 40 -72 40 c-10 0 -19 -1.600 -27 -4.600 z" fill={BODY_DARK} opacity=".55" />
        <rect x="48" y="58" width="104" height="78" rx="38" fill={FACE} />
        <g className="v-cheeks" fill="#ff9db5" opacity=".75"><ellipse cx="66" cy="112" rx="8" ry="5.500" /><ellipse cx="134" cy="112" rx="8" ry="5.500" /></g>
        {closed ? <g stroke="#1c0f30" strokeWidth="5.500" fill="none" strokeLinecap="round">{mood === "happy" ? <><path d="M69 95 q9 -12 18 0" /><path d="M113 95 q9 -12 18 0" /></> : <><path d="M69 92 q9 8 18 0" /><path d="M113 92 q9 8 18 0" /></>}</g>
          : <g className="v-eyes"><g className="v-look"><ellipse cx="78" cy="92" rx="8.500" ry="11" fill="#1c0f30" /><ellipse cx="122" cy="92" rx="8.500" ry="11" fill="#1c0f30" /><circle cx="81" cy="88" r="3.200" fill="#fff" /><circle cx="125" cy="88" r="3.200" fill="#fff" /></g></g>}
        {mood === "refused" && <g stroke="#1c0f30" strokeWidth="5" strokeLinecap="round"><path d="M67 76 l18 6" /><path d="M133 76 l-18 6" /></g>}
        <Mouth mood={mood} />
        {/* headset */}
        <path d="M32 92 c0 -46 28 -74 68 -74 s68 28 68 74" fill="none" stroke={EAR} strokeWidth="9" strokeLinecap="round" />
        <rect x="20" y="80" width="22" height="38" rx="11" fill={EAR} /><rect x="158" y="80" width="22" height="38" rx="11" fill={EAR} />
        <path d="M31 116 c2 22 18 32 40 32" fill="none" stroke={EAR} strokeWidth="6" strokeLinecap="round" /><circle cx="75" cy="148" r="7" fill="#1c0f30" />
      </g>
      {EXTRA[mood]}
    </svg>
  );
}

// ---------------------------------------------------------------- stickers
export const STICKERS: Record<string, { mood: Mood; name: string; bg: string }> = {
  ask: { mood: "reading", name: "Bookworm", bg: "#c9f0ec" }, verify: { mood: "keypad", name: "Key holder", bg: "#ffe2b8" }, action: { mood: "happy", name: "Card saver", bg: "#c8f2db" },
  switch: { mood: "languages", name: "Polyglot", bg: "#ffd3e2" }, trick: { mood: "refused", name: "Unfoolable", bg: "#ffd2cf" }, transfer: { mood: "transfer", name: "Good hands", bg: "#d5e2ff" },
  audit: { mood: "search", name: "Detective", bg: "#e4d8fb" },
};

/** A die-cut sticker. Locked ones show only the outline. */
export function Sticker({ id, size = 96, locked, tilt = -4 }: { id: string; size?: number; locked?: boolean; tilt?: number }) {
  const s = STICKERS[id];
  return (
    <span role="img" aria-label={locked ? `${s.name} sticker, not earned yet` : `${s.name} sticker`} style={{ width: size, height: size, background: locked ? "var(--color-muted)" : s.bg, rotate: `${tilt}deg` }}
      className={cx("sticker relative grid shrink-0 place-items-center rounded-full", locked && "is-locked")}>
      <Vaani mood={s.mood} size={size * 0.8} />
    </span>
  );
}

/** Confetti over the whole window, once. */
export function Confetti({ run }: { run: number }) {
  if (!run) return null;
  const colours = ["#6b3fc0", "#ff8a3d", "#0f8f86", "#d6336c", "#ffc24b", "#2f6fd6"];
  return (
    <div key={run} aria-hidden className="confetti pointer-events-none fixed inset-0 z-[60] overflow-hidden">
      {Array.from({ length: 46 }, (_, i) => <i key={i} style={{ left: `${(i * 37) % 100}%`, background: colours[i % colours.length], animationDelay: `${(i % 9) * 45}ms`, ["--dx" as any]: `${((i * 53) % 160) - 80}px`, ["--r" as any]: `${(i * 97) % 720}deg`, borderRadius: i % 3 ? 2 : 99, height: i % 3 ? 14 : 9 }} />)}
    </div>
  );
}

/** "You earned a sticker", slides in and leaves by itself. */
export function StickerToast({ id, left, onDone }: { id: string | null; left: number; onDone: () => void }) {
  useEffect(() => { if (!id) return; const t = setTimeout(onDone, 5200); return () => clearTimeout(t); }, [id]);
  if (!id) return null;
  return (
    <div key={id} role="status" className="sticker-toast fixed top-[68px] left-1/2 z-50 flex items-center gap-3 rounded-2xl bg-ink py-2.5 pr-5 pl-2.5 lg:top-auto lg:bottom-[190px] lg:left-3 text-on-ink shadow-pop">
      <Sticker id={id} size={76} />
      <div><p className="text-[13px] text-on-ink-2">New sticker</p><p className="font-display text-[21px] leading-tight font-semibold">{STICKERS[id].name}</p><p className="mt-0.5 text-[13px] text-on-ink-2">{left ? `${left} more to collect` : "That's all of them!"}</p></div>
    </div>
  );
}

/** Fades and lifts its children in when they scroll into view. */
export function Reveal({ children, className, delay = 0 }: { children: ReactNode; className?: string; delay?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [on, setOn] = useState(false);
  useEffect(() => {
    // Fast scrolling can deliver "not visible" and "visible" in one batch, so look at all of them.
    const io = new IntersectionObserver((seen) => { if (seen.some((e) => e.isIntersecting)) { setOn(true); io.disconnect(); } }, { rootMargin: "0px 0px -8% 0px" });
    io.observe(ref.current!);
    return () => io.disconnect();
  }, []);
  return <div ref={ref} data-on={on} style={{ transitionDelay: `${delay}ms` }} className={cx("appear", className)}>{children}</div>;
}

/** Counts up to the number inside a text such as "39 of 39", once it is visible. */
export function CountUp({ text }: { text: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const [shown, setShown] = useState(text);
  useEffect(() => {
    const goal = parseFloat(text), digits = text.match(/^[\d.]+/)?.[0];
    if (!digits || !goal || matchMedia("(prefers-reduced-motion: reduce)").matches) { setShown(text); return; }
    const places = digits.split(".")[1]?.length ?? 0, rest = text.slice(digits.length);
    let raf = 0;
    const io = new IntersectionObserver((seen) => {
      if (!seen.some((e) => e.isIntersecting)) return;
      io.disconnect();
      const t0 = performance.now();
      const step = (t: number) => { const k = Math.min(1, (t - t0) / 900); setShown((goal * (1 - (1 - k) ** 3)).toFixed(places) + rest); if (k < 1) raf = requestAnimationFrame(step); };
      raf = requestAnimationFrame(step);
    });
    io.observe(ref.current!);
    return () => { io.disconnect(); cancelAnimationFrame(raf); };
  }, [text]);
  return <span ref={ref} className="tnum">{shown}</span>;
}
