// Endpoint documentation built from /openapi.json (so it always matches the backend), with a live request form for each.
import { useEffect, useState } from "react";
import { Play } from "lucide-react";
import { btn, cx, Segmented } from "./ui";
import { highlight, md, slug } from "./Docs";

type Param = { name: string; in: string; required?: boolean; schema: { type?: string; default?: unknown } };
type Field = { name: string; type: string; required: boolean; description: string };
export type Endpoint = { method: string; path: string; summary: string; description: string; tag: string; params: Param[]; fields: Field[]; body: string | null; responses: { code: string; description: string; example: unknown }[] };
let tags: { name: string; description: string }[] = [];

export async function loadEndpoints(): Promise<Endpoint[]> {
  const res = await fetch("/openapi.json");
  if (!res.ok) throw new Error(`openapi.json: ${res.status}`);
  const spec = await res.json();
  tags = spec.tags ?? [];
  const all: Endpoint[] = Object.entries<any>(spec.paths).flatMap(([path, ops]) => Object.entries<any>(ops).map(([method, op]) => {
    const ref = op.requestBody?.content?.["application/json"]?.schema?.$ref?.split("/").pop();
    const schema = ref ? spec.components.schemas[ref] : null;
    const props = Object.entries<any>(schema?.properties ?? {});
    return {
      method: method.toUpperCase(), path, summary: op.summary, description: op.description ?? "", tag: op.tags?.[0] ?? "", params: op.parameters ?? [],
      fields: props.map(([name, p]) => ({ name, type: p.type, required: !!schema.required?.includes(name), description: p.description ?? "" })),
      body: schema ? JSON.stringify(Object.fromEntries(props.map(([n, p]) => [n, p.examples?.[0] ?? p.default ?? null])), null, 2) : null,
      responses: Object.entries<any>(op.responses).filter(([code]) => code !== "422").map(([code, r]) => ({ code, description: r.description, example: r.content?.["application/json"]?.example })),
    };
  }));
  return tags.flatMap((t) => all.filter((e) => e.tag === t.name));
}

const pretty = (v: unknown) => JSON.stringify(v, null, 2);
/** Shell-safe single quoting for the curl sample. */
const sq = (s: string) => `'${s.replace(/'/g, "'\\''")}'`;

function sample(lang: "curl" | "python" | "js", e: Endpoint, url: string, body: string | null) {
  const full = location.origin + url;
  if (lang === "curl") return `curl${e.method === "POST" ? " -X POST" : ""} ${sq(full)}${body ? ` \\\n  -H 'Content-Type: application/json' \\\n  -d ${sq(compact(body))}` : ""}`;
  if (lang === "js") return `const res = await fetch(${JSON.stringify(full)}${e.method === "POST" ? `, {\n  method: "POST",${body ? `\n  headers: { "Content-Type": "application/json" },\n  body: JSON.stringify(${compact(body)}),` : ""}\n}` : ""});\nconsole.log(await res.json());`;
  return `import httpx\n\nres = httpx.${e.method.toLowerCase()}(\n    ${JSON.stringify(full)},${body ? `\n    json=${compact(body).replace(/: ?true\b/g, ": True").replace(/: ?false\b/g, ": False")},` : ""}\n)\nprint(res.json())`;
}
function compact(body: string) { try { return JSON.stringify(JSON.parse(body)).replace(/":/g, '": '); } catch { return body; } }

const Method = ({ m }: { m: string }) => <span className={cx("rounded-md px-2 py-0.5 font-mono text-[12.5px] font-medium", m === "GET" ? "bg-[#e3f1fb] text-info" : "bg-brand-2 text-brand")}>{m}</span>;

export default function ApiReference({ endpoints }: { endpoints: Endpoint[] }) {
  const [callId, setCallId] = useState("");
  if (!endpoints.length) return <p className="mt-8 rounded-lg bg-muted px-4 py-3 text-[14.5px] text-fg-2">Loading the endpoint list from this server. If it doesn't appear, the API isn't running.</p>;
  return (
    <div className="mt-14">
      {tags.map((t) => (
        <section key={t.name} className="mb-6">
          <h2 className="border-t-2 border-brand pt-5 text-[30px] font-bold">{t.name}</h2>
          <p className="mt-1 text-[15.5px] text-fg-2">{t.description}</p>
          {endpoints.filter((e) => e.tag === t.name).map((e) => <Operation key={e.method + e.path} e={e} callId={callId} setCallId={setCallId} />)}
        </section>
      ))}
    </div>
  );
}

function Operation({ e, callId, setCallId }: { e: Endpoint; callId: string; setCallId: (id: string) => void }) {
  const [lang, setLang] = useState<"curl" | "python" | "js">("curl");
  const [query, setQuery] = useState<Record<string, boolean>>({});
  const [body, setBody] = useState(e.body ?? "");
  const [out, setOut] = useState<{ status: number; ms: number; text: string } | { error: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [view, setView] = useState("0");
  const needsCall = e.path.includes("{call_id}");
  const qs = new URLSearchParams(Object.entries(query).filter(([, v]) => v).map(([k]) => [k, "true"])).toString();
  const url = e.path.replace("{call_id}", callId ? encodeURIComponent(callId) : "CALL_ID") + (qs ? `?${qs}` : "");
  useEffect(() => { setOut(null); }, [e]);

  async function send() {
    if (query.clear_audit && !confirm("This deletes every call record on this server and can't be undone. Continue?")) return;
    if (e.body) { try { JSON.parse(body); } catch { setOut({ error: "The request body isn't valid JSON. Check quotes and commas." }); return; } }
    setBusy(true);
    const t0 = performance.now();
    try {
      const res = await fetch(url, e.method === "GET" ? {} : { method: e.method, headers: { "Content-Type": "application/json" }, body: e.body ? body : undefined });
      const data = await res.json();
      setOut({ status: res.status, ms: Math.round(performance.now() - t0), text: pretty(data) });
      if (e.path === "/api/call/start" && data.call_id) setCallId(data.call_id);
      if (e.path === "/api/desk" && data[0]) setCallId(data[0].call_id);  // only a transferred call can be taken
    } catch { setOut({ error: "No answer from the server. Is it running?" }); } finally { setBusy(false); }
  }

  const input = "w-full rounded-lg border border-line-2 bg-bg px-3 font-mono text-[13px] focus:border-brand focus:outline-none";
  return (
    <article id={slug(e.summary)} data-endpoint={`${e.method} ${e.path}`} className="border-b border-line py-10">
      <h3 className="text-[24px] font-semibold">{e.summary}</h3>
      <p className="mt-2 flex flex-wrap items-center gap-2.5 font-mono text-[14px]"><Method m={e.method} />{e.path}</p>
      <div className="prose mt-3" dangerouslySetInnerHTML={{ __html: md.parse(e.description) as string }} />
      {(e.fields.length > 0 || e.params.length > 0) && (
        <div className="prose"><div className="table"><table>
          <thead><tr><th>Input</th><th>Where</th><th>Type</th><th>Description</th></tr></thead>
          <tbody>
            {e.params.map((p) => <tr key={p.name}><td><code>{p.name}</code></td><td>{p.in}</td><td>{p.schema.type}</td><td>{p.name === "call_id" ? `Required. The ID from ${e.path.startsWith("/api/desk") ? "List transfers" : "Start a call"}.` : `Optional. Default ${String(p.schema.default)}.`}</td></tr>)}
            {e.fields.map((f) => <tr key={f.name}><td><code>{f.name}</code></td><td>body</td><td>{f.type}</td><td>{f.required ? "Required. " : "Optional. "}<span dangerouslySetInnerHTML={{ __html: md.parseInline(f.description) as string }} /></td></tr>)}
          </tbody></table></div></div>
      )}

      <div className="grid gap-4 xl:grid-cols-2">
        <div className="min-w-0 rounded-xl border border-line bg-subtle p-4">
          <p className="mb-3 text-[14px] font-semibold">Try it</p>
          <div className="space-y-3">
            {needsCall && <label className="block text-[13px] text-fg-2">call_id<input value={callId} onChange={(ev) => setCallId(ev.target.value.trim())} placeholder={`Send ${e.path.startsWith("/api/desk") ? "List transfers" : "Start a call"} first, or paste an ID`} className={cx(input, "mt-1 h-9")} /></label>}
            {e.params.filter((p) => p.in === "query").map((p) => <label key={p.name} className="flex items-center gap-2.5 text-[13.5px] text-fg-2"><input type="checkbox" className="switch" checked={!!query[p.name]} onChange={(ev) => setQuery({ ...query, [p.name]: ev.target.checked })} />{p.name}</label>)}
            {e.body && <label className="block text-[13px] text-fg-2">Body<textarea value={body} onChange={(ev) => setBody(ev.target.value)} spellCheck={false} rows={Math.min(8, body.split("\n").length + 1)} className={cx(input, "mt-1 block resize-y py-2 leading-relaxed")} /></label>}
            <button data-send onClick={send} disabled={busy || (needsCall && !callId)} className={btn.primary}><Play className="size-3.5" />{busy ? "Sending…" : "Send request"}</button>
          </div>
          {out && ("error" in out ? <p role="alert" className="mt-3 text-[13.5px] text-bad">{out.error}</p> : (
            <div aria-live="polite" className="mt-4"><p className="mb-1.5 text-[13px]"><span className={cx("font-semibold", out.status < 400 ? "text-ok" : "text-bad")}>{out.status}</span><span className="tnum text-fg-3"> in {out.ms} ms</span></p>
              <div className="codeblock !my-0"><button data-copy>Copy</button><pre data-response tabIndex={0} className="max-h-80" dangerouslySetInnerHTML={{ __html: highlight(out.text, "json") }} /></div></div>
          ))}
        </div>
        <div className="min-w-0">
          <Segmented label="Code sample" value={lang} onChange={setLang} options={[["curl", "curl"], ["python", "Python"], ["js", "JavaScript"]]} />
          <div className="codeblock !mt-2 !mb-4"><button data-copy>Copy</button><pre tabIndex={0} dangerouslySetInnerHTML={{ __html: highlight(sample(lang, e, url, e.body ? body : null), lang === "js" ? "javascript" : lang === "curl" ? "bash" : lang) }} /></div>
          {e.responses.length > 1 ? <Segmented label="Example response" value={view} onChange={setView} options={e.responses.map((r, n) => [String(n), `${r.code} example`])} /> : <p className="text-[13px] text-fg-2">{e.responses[0].code} example</p>}
          <p className="mt-2 text-[13.5px] text-fg-2">{e.responses[+view].description}</p>
          <div className="codeblock !mt-2 !mb-0"><button data-copy>Copy</button><pre tabIndex={0} className="max-h-72" dangerouslySetInnerHTML={{ __html: highlight(pretty(e.responses[+view].example), "json") }} /></div>
        </div>
      </div>
    </article>
  );
}
