// Documentation: renders docs/guide/*.md (the same files GitHub shows), draws their Mermaid diagrams,
// and adds a live request form for every API endpoint, generated from the backend's /openapi.json.
import { useEffect, useMemo, useRef, useState, type MouseEvent } from "react";
import { ArrowLeft, ArrowRight, Search } from "lucide-react";
import { Marked } from "marked";
import ApiReference, { type Endpoint, loadEndpoints } from "./ApiReference";
import { cx, Nav } from "./ui";
import { callLink, PROMPTS } from "./prompts";

const files = import.meta.glob<string>("../../docs/guide/*.md", { query: "?raw", import: "default", eager: true });
const TEXT: Record<string, string> = Object.fromEntries(Object.entries(files).map(([p, t]) => [p.split("/").pop()!.replace(".md", ""), t.replace(/\r\n/g, "\n")]));
const SECTIONS: [string, string[]][] = [
  ["Start here", ["overview", "quick-start", "reproduce", "using-the-app", "glossary", "troubleshooting"]],
  ["How it works", ["call-flow", "voice", "control-layer", "understanding", "knowledge-base", "audit-privacy", "sample-audit-trail", "data-storage", "design-decisions"]],
  ["Build with it", ["api", "integration", "extending", "configuration", "testing", "limits-and-disclosure"]],
];
const ORDER = SECTIONS.flatMap(([, p]) => p).filter((p) => TEXT[p]);
const title = (p: string) => TEXT[p].match(/^# (.+)$/m)![1];

export const slug = (s: string) => s.toLowerCase().replace(/<[^>]+>/g, "").replace(/[^\p{L}\p{N}\s-]/gu, "").trim().replace(/\s+/g, "-");
const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const PHRASES = new Set(PROMPTS.flatMap((p) => Object.values(p.say)));

/** Small syntax colouring for the languages used in these docs. Every piece of text is escaped. */
const WORDS: Record<string, string> = {
  python: "import|from|def|for|in|if|return|and|not|as|with|assert|print|None|True|False", javascript: "const|let|await|async|if|throw|new|return|import|from",
  json: "true|false|null", bash: "curl|cd|pip|python|npm|node|git",
};
export function highlight(text: string, lang = "") {
  const words = WORDS[lang];
  if (!words) return esc(text);
  const comment = lang === "javascript" ? "\\/\\/[^\\n]*" : lang === "json" ? "(?!)" : "(?<=^|\\s)#[^\\n]*";
  const rx = new RegExp(`("(?:\\\\.|[^"\\\\\\n])*"|'(?:\\\\.|[^'\\\\\\n])*'|\`[^\`]*\`)(\\s*:)?|(${comment})|\\b(${words})\\b|\\b(\\d+(?:\\.\\d+)?)\\b`, "gm");
  let out = "", at = 0;
  for (const m of text.matchAll(rx)) {
    const [all, str, colon, com, word, num] = m;
    const kind = str ? (colon && lang === "json" ? "key" : "str") : com ? "com" : word ? "word" : num ? "num" : "";
    out += esc(text.slice(at, m.index)) + `<span class="tk-${kind}">${esc(str ?? all)}</span>` + esc(str ? colon ?? "" : "");
    at = m.index + all.length;
  }
  return out + esc(text.slice(at));
}
// Guide pages open in the app; other files of the repository (../../kb/README.md, ../screenshots/...) open on GitHub.
const REPO = "https://github.com/ayushYadav1107/AU_Vaani/blob/main/";
const pageHref = (href: string) => (href.startsWith("../") ? new URL(href, REPO + "docs/guide/").href : href.replace(/^([\w-]+)\.md/, "/docs/$1"));

// Only this repository's own Markdown is rendered here, never user input.
export const md = new Marked({
  renderer: {
    heading({ tokens, depth, text }) {
      const link = depth === 1 ? "" : `<a class="anchor" href="#${slug(text)}" aria-label="Link to this section"></a>`;
      return `<h${depth} id="${slug(text)}">${this.parser.parseInline(tokens)}${link}</h${depth}>`;
    },
    blockquote({ tokens }) {  // GitHub's "> [!NOTE]" boxes
      const body = this.parser.parse(tokens), m = body.match(/^<p>\[!(NOTE|TIP|WARNING)\]\s*/);
      if (!m) return `<blockquote>${body}</blockquote>`;
      const name = m[1][0] + m[1].slice(1).toLowerCase();
      return `<blockquote class="${name.toLowerCase()}"><p class="kind">${name}</p><p>${body.slice(m[0].length)}</blockquote>`;
    },
    link({ href, tokens }) { return `<a href="${pageHref(href)}">${this.parser.parseInline(tokens)}</a>`; },
    code({ text, lang }) {
      if (lang === "mermaid") return `<div class="diagram" data-code="${encodeURIComponent(text)}"><div class="canvas">Drawing the diagram…</div><button data-zoom>Enlarge</button></div>`;
      return `<div class="codeblock"><button data-copy>Copy</button><pre tabindex="0"><code>${highlight(text, lang)}</code></pre></div>`;
    },
    table(token) {
      const cell = (c: any, tag: string) => {
        const phrase = c.text.replace(/^"|"$/g, "");  // a sentence Vaani knows becomes a link that says it
        return `<${tag}>${PHRASES.has(phrase) ? `<a class="say" title="Say this on a new call" href="${esc(callLink(phrase))}">${esc(phrase)}</a>` : this.parser.parseInline(c.tokens)}</${tag}>`;
      };
      const head = token.header.some((c) => c.text) ? `<thead><tr>${token.header.map((c) => cell(c, "th")).join("")}</tr></thead>` : "";
      return `<div class="table"><table>${head}<tbody>${token.rows.map((r) => `<tr>${r.map((c) => cell(c, "td")).join("")}</tr>`).join("")}</tbody></table></div>`;
    },
  },
});

let mermaidReady: Promise<any> | null = null;
let seq = 0;
async function drawDiagrams(root: HTMLElement) {
  const nodes = [...root.querySelectorAll<HTMLElement>(".diagram")];
  if (!nodes.length) return;
  mermaidReady ??= import("mermaid").then(async ({ default: m }) => {
    // Text is measured while drawing, so give the fonts a moment, but never let a slow network hold up the diagrams.
    await Promise.race([document.fonts.ready, new Promise((r) => setTimeout(r, 1500))]);
    m.initialize({
      startOnLoad: false, theme: "base", securityLevel: "strict", fontFamily: '"IBM Plex Sans", "IBM Plex Sans Devanagari", sans-serif',
      themeVariables: {
        fontSize: "14px", primaryColor: "#ffffff", primaryBorderColor: "#8f74b8", primaryTextColor: "#1b1226", lineColor: "#6f5a91", secondaryColor: "#efe7fb", tertiaryColor: "#f0edf7",
        clusterBkg: "#f0edf7", clusterBorder: "#d2cbe0", edgeLabelBackground: "#f9f8fc", noteBkgColor: "#fff0e4", noteBorderColor: "#f0b184", noteTextColor: "#1b1226",
        actorBkg: "#ffffff", actorBorder: "#8f74b8", actorTextColor: "#1b1226", signalColor: "#52475f", signalTextColor: "#1b1226", labelBoxBkgColor: "#efe7fb", labelBoxBorderColor: "#8f74b8",
        activationBkgColor: "#efe7fb", sequenceNumberColor: "#ffffff", pie1: "#6b35a8", pie2: "#e0611a", pieOpacity: "1", pieSectionTextColor: "#ffffff", pieStrokeColor: "#ffffff", pieOuterStrokeWidth: "0px",
      },
      flowchart: { useMaxWidth: true, curve: "basis", nodeSpacing: 30, rankSpacing: 30, padding: 10, wrappingWidth: 180 }, sequence: { useMaxWidth: true, mirrorActors: false, actorMargin: 20, width: 118 }, state: { useMaxWidth: true }, er: { useMaxWidth: true },
    });
    return m;
  });
  const mermaid = await mermaidReady;
  for (const n of nodes) {
    const canvas = n.querySelector<HTMLElement>(".canvas")!;
    try {
      const { svg } = await mermaid.render(`diagram-${++seq}`, decodeURIComponent(n.dataset.code!));
      canvas.innerHTML = svg;
      const el = canvas.querySelector("svg")!;  // shrink to fit, but never below 78%: scroll sideways instead of unreadable text
      const natural = el.viewBox.baseVal.width;
      el.style.minWidth = `${Math.round(natural * 0.78)}px`;
      if (natural * 0.78 > canvas.clientWidth - 40) canvas.style.justifyContent = "flex-start";
    } catch (e) {
      console.error(e);
      canvas.innerHTML = `<pre>${esc(decodeURIComponent(n.dataset.code!))}</pre>`;
    }
  }
}

type Hit = { href: string; page: string; heading: string; line: string };
function search(q: string, endpoints: Endpoint[]): Hit[] {
  const needle = q.toLowerCase(), hits: Hit[] = [];
  for (const e of endpoints) if (`${e.summary} ${e.method} ${e.path}`.toLowerCase().includes(needle)) hits.push({ href: `/docs/api#${slug(e.summary)}`, page: "API reference", heading: e.summary, line: `${e.method} ${e.path}` });
  for (const p of ORDER) {
    let heading = title(p), fence = false;
    for (const line of TEXT[p].split("\n")) {
      if (line.startsWith("```")) fence = !fence;
      const h = !fence && line.match(/^#{1,3} (.+)$/);
      if (h) heading = h[1];
      if (!fence && line.toLowerCase().includes(needle) && !hits.some((x) => x.page === title(p) && x.heading === heading))
        hits.push({ href: `/docs/${p}#${slug(heading)}`, page: title(p), heading, line: line.replace(/[#*`>|]/g, " ").trim() });
    }
  }
  return hits.slice(0, 12);
}

export default function Docs() {
  const here = () => { const p = location.pathname.replace(/^\/docs\/?/, ""); return TEXT[p] && p !== "README" ? p : "overview"; };
  const [page, setPage] = useState(here);
  const [q, setQ] = useState("");
  const [endpoints, setEndpoints] = useState<Endpoint[]>([]);
  const [current, setCurrent] = useState("");
  const body = useRef<HTMLDivElement>(null);
  const article = useRef<HTMLElement>(null);
  const zoom = useRef<HTMLDialogElement>(null);
  const searchBox = useRef<HTMLInputElement>(null);
  const html = useMemo(() => md.parse(TEXT[page]) as string, [page]);
  const toc = useMemo(() => [...html.matchAll(/<h2 id="([^"]+)">(.*?)<\/h2>/g)].map((m) => ({ id: m[1], text: m[2].replace(/<[^>]+>/g, "").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&") }))
    .concat(page === "api" ? endpoints.map((e) => ({ id: slug(e.summary), text: e.summary })) : []), [html, page, endpoints]);

  useEffect(() => { loadEndpoints().then(setEndpoints).catch(() => {}); }, []);
  useEffect(() => {
    document.title = `${title(page)} · AU Vaani docs`;
    let alive = true;
    const toHash = () => { const el = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1))); el ? el.scrollIntoView() : scrollTo(0, 0); };
    body.current!.innerHTML = html;  // set by hand so React never overwrites the drawn diagrams
    toHash();
    drawDiagrams(body.current!).then(() => { if (alive && location.hash) toHash(); });
    return () => { alive = false; };
  }, [html, page]);
  useEffect(() => { if (page === "api" && endpoints.length && location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView(); }, [page, endpoints]);

  useEffect(() => {  // highlight the section being read
    const onScroll = () => setCurrent(toc.filter((t) => (document.getElementById(t.id)?.getBoundingClientRect().top ?? 1e9) < 140).at(-1)?.id ?? "");
    onScroll();
    addEventListener("scroll", onScroll, { passive: true });
    return () => removeEventListener("scroll", onScroll);
  }, [toc]);
  useEffect(() => {
    const onPop = () => setPage(here());
    const onKey = (e: KeyboardEvent) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); searchBox.current?.focus(); } };
    addEventListener("popstate", onPop); addEventListener("keydown", onKey);
    return () => { removeEventListener("popstate", onPop); removeEventListener("keydown", onKey); };
  }, []);

  /** One handler for links between guide pages, copy buttons and diagram zoom. */
  function onClick(e: MouseEvent) {
    const el = e.target as HTMLElement;
    const copy = el.closest<HTMLElement>("[data-copy]");
    if (copy) { navigator.clipboard.writeText(copy.parentElement!.querySelector("pre")!.innerText).then(() => { copy.textContent = "Copied"; setTimeout(() => (copy.textContent = "Copy"), 1500); }); return; }
    const z = el.closest("[data-zoom]");
    if (z) {
      const svg = z.parentElement!.querySelector("svg");
      if (svg) { zoom.current!.querySelector("div")!.replaceChildren(svg.cloneNode(true)); zoom.current!.showModal(); }
      return;
    }
    const a = el.closest("a");
    const url = a && new URL(a.href);
    if (!url || url.origin !== location.origin || !/^\/docs(\/|$)/.test(url.pathname) || e.ctrlKey || e.metaKey || e.shiftKey) return;
    if (url.pathname === location.pathname && url.hash) { setQ(""); return; }  // same page: the browser scrolls
    e.preventDefault();
    history.pushState(null, "", url);
    setPage(here()); setQ("");
    if (url.hash) document.getElementById(url.hash.slice(1))?.scrollIntoView(); else scrollTo(0, 0);
  }

  const i = ORDER.indexOf(page), hits = q.trim().length > 1 ? search(q.trim(), endpoints) : null;
  return (
    <div onClick={onClick}>
      <Nav active="/docs" />
      <div className="mx-auto grid max-w-[1440px] lg:grid-cols-[264px_minmax(0,1fr)] xl:grid-cols-[264px_minmax(0,1fr)_232px]">
        <aside className="border-line px-4 pt-6 lg:sticky lg:top-14 lg:h-[calc(100vh-3.5rem)] lg:overflow-auto lg:border-r lg:pb-10">
          <label className="flex h-10 items-center gap-2 rounded-lg border border-line-2 px-3 focus-within:border-brand"><Search className="size-4 shrink-0 text-fg-3" />
            <input ref={searchBox} type="search" value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Escape") setQ(""); }} placeholder="Search the docs" aria-label="Search the docs" className="w-full bg-transparent text-[14px] placeholder:text-fg-3 focus:outline-none" /></label>
          {hits ? (
            <ul className="mt-4 space-y-0.5">
              {!hits.length && <li className="px-3 py-2 text-[14px] text-fg-3">Nothing found for "{q}".</li>}
              {hits.map((h, n) => <li key={n}><a href={h.href} className="block rounded-lg px-3 py-2 hover:bg-muted"><span className="block text-[14px] font-medium text-fg">{h.heading}</span><span className="block truncate text-[12.5px] text-fg-3">{h.page === h.heading ? h.line : `${h.page}: ${h.line}`}</span></a></li>)}
            </ul>
          ) : (
            <nav aria-label="Docs" className="mt-5 grid grid-cols-2 gap-x-4 gap-y-5 sm:grid-cols-3 lg:grid-cols-1">
              {SECTIONS.map(([name, pages]) => (
                <div key={name}>
                  <p className="mb-1.5 px-3 font-display text-[16px] font-semibold">{name}</p>
                  {pages.map((p) => <a key={p} href={`/docs/${p}`} aria-current={p === page ? "page" : undefined} className={cx("block rounded-lg px-3 py-1.5 text-[14px] transition-colors", p === page ? "bg-brand-2 font-medium text-brand" : "text-fg-2 hover:bg-muted hover:text-fg")}>{title(p)}</a>)}
                </div>
              ))}
            </nav>
          )}
        </aside>

        <main ref={article} className="min-w-0 px-5 pt-10 pb-24 sm:px-8 lg:px-10">
          <div className={cx("mx-auto", page === "api" ? "max-w-[920px]" : "max-w-[840px]")}>
            <div ref={body} className="prose" />
            {page === "api" && <ApiReference endpoints={endpoints} />}
            <nav aria-label="Previous and next" className="mt-16 grid gap-3 border-t border-line pt-6 sm:grid-cols-2">
              {i > 0 ? <a href={`/docs/${ORDER[i - 1]}`} className="group flex items-center gap-3 rounded-lg px-3 py-3 hover:bg-muted"><ArrowLeft className="size-4 text-fg-3" /><span><span className="block text-[13px] text-fg-3">Previous</span><span className="font-medium">{title(ORDER[i - 1])}</span></span></a> : <span />}
              {i < ORDER.length - 1 && <a href={`/docs/${ORDER[i + 1]}`} className="group flex items-center justify-end gap-3 rounded-lg px-3 py-3 text-right hover:bg-muted"><span><span className="block text-[13px] text-fg-3">Next</span><span className="font-medium">{title(ORDER[i + 1])}</span></span><ArrowRight className="size-4 text-fg-3" /></a>}
            </nav>
          </div>
        </main>

        <aside className="sticky top-14 hidden h-[calc(100vh-3.5rem)] overflow-auto pt-11 pr-6 pb-10 xl:block">
          {toc.length > 1 && <nav aria-label="On this page"><p className="mb-2 text-[13px] font-medium text-fg">On this page</p>
            {toc.map((t) => <a key={t.id} href={`#${t.id}`} className={cx("block border-l-2 py-1 pl-3 text-[13px] leading-snug transition-colors", t.id === current ? "border-brand font-medium text-brand" : "border-line text-fg-3 hover:text-fg")}>{t.text}</a>)}</nav>}
        </aside>
      </div>
      <dialog ref={zoom} className="zoom" aria-label="Enlarged diagram" onClick={(e) => { if (e.target === e.currentTarget) e.currentTarget.close(); }}>
        <form method="dialog" className="mb-2 text-right"><button className="rounded-lg border border-line-2 px-3 py-1 text-[13px]">Close</button></form><div />
      </dialog>
    </div>
  );
}
