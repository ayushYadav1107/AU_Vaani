// Audit & analytics: every call leaves a masked, explainable record.
import { useEffect, useRef, useState, type ReactNode } from "react";
import { ChevronRight, Download, PlayCircle, Search, X } from "lucide-react";
import { api, btn, cx, INTENT, intentName, LANG, Segmented, Shell, Status, type Tone } from "./ui";
import { CallsOverTime, ReplyTime } from "./charts";
import { runSampleCalls, SAMPLE_COUNT } from "./sample";
import { completeMissions, doneMissions, MISSIONS } from "./prompts";
import Vaani, { CountUp, StickerToast } from "./Character";

const REASON: Record<string, string> = {
  caller_asked: "Caller asked for a person", sensitive_request: "Dispute, fraud or complaint", frustration: "Frustration detected",
  low_confidence: "Low confidence twice", auth_failed: "Authentication failed", service_unavailable: "Bank service down",
  action_failed: "Action not confirmed", accepted_offer: "Accepted specialist offer",
};
const OUTCOME: Record<string, [string, Tone]> = { resolved: ["Resolved", "ok"], transferred: ["Transferred", "warn"], ended: ["Ended", "neutral"], in_progress: ["In progress", "info"] };
const KIND: Record<string, string> = {
  caller: "Caller", bot: "Vaani", nlu: "NLU", dialog: "Dialogue", auth: "Auth", control: "Control", tool: "Bank API", confirm: "Confirm",
  action: "Action", kb: "Knowledge", escalation: "Transfer", dtmf: "Keypad", redaction: "Redaction", lang: "Language", system: "System",
};
/** "14:25" today, "19 Dec, 14:25" on other days */
function when(ts: number) {
  const d = new Date(ts * 1000), time = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  return d.toDateString() === new Date().toDateString() ? time : `${d.toLocaleDateString([], { day: "numeric", month: "short" })}, ${time}`;
}
const duration = (c: any) => { const s = Math.round((c.ended_at ?? c.started_at) - c.started_at); return s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${s % 60} s`; };
const SMALL_TALK = ["affirm", "deny", "greet", "goodbye"];
const FILTERS = ["All", "Resolved", "Transferred"] as const;

function provenance(e: any) {  // how each decision was made, so the trail is explainable
  const d = e.detail || {};
  if (e.kind === "nlu" && d.source) return d.source === "llm" ? `via LLM (${d.model})` : `via rules`;
  if (e.kind === "kb" && d.file) return `${d.file} › ${d.section} · ${d.mode}${d.bm25 != null ? ` · BM25 ${d.bm25}` : ""}`;
  return "";
}

export default function Dashboard() {
  const [s, setS] = useState<any>(null);
  const [calls, setCalls] = useState<any[]>([]);
  const [updated, setUpdated] = useState("");
  const [ok, setOk] = useState<boolean | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [detail, setDetail] = useState<any>(null);
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>("All");
  const [q, setQ] = useState("");
  const [sticker, setSticker] = useState<string | null>(null);
  const [view, setView] = useState<"talk" | "all">("talk");
  const [sample, setSample] = useState<string | null>(null);
  const refreshRef = useRef<() => void>(() => {});

  useEffect(() => {
    const refresh = () => Promise.all([api("/api/stats"), api("/api/calls")])
      .then(([st, c]) => { setS(st); setCalls(c); setOk(true); setUpdated(new Date().toLocaleTimeString()); })
      .catch(() => setOk(false));
    document.title = "Dashboard · AU Vaani";
    refreshRef.current = refresh;
    refresh();
    setSelected(new URLSearchParams(location.search).get("call"));
    const id = setInterval(refresh, 5000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => { if (selected) { api(`/api/calls/${selected}`).then(setDetail).catch(() => setSelected(null)); if (!doneMissions().includes("audit")) { completeMissions(["audit"]); setSticker("audit"); } } }, [selected]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setSelected(null); };
    addEventListener("keydown", onKey);
    return () => removeEventListener("keydown", onKey);
  }, []);

  // The conversation view keeps the words, the keypad, anything refused and the hand-over.
  const inView = (ev: any) => view === "all" || ["caller", "bot", "dtmf", "escalation", "action"].includes(ev.kind) || ev.status === "blocked";
  const e = s?.effort, a = e?.assumptions;
  const intents: Record<string, number> = s ? Object.fromEntries(Object.entries<number>(s.intents).filter(([k]) => !SMALL_TALK.includes(k))) : {};
  const describe = (c: any) => {
    const langs = JSON.parse(c.languages || "[]").map((l: string) => LANG[l] || l).join(", ");
    const its = [...new Set<string>(JSON.parse(c.intents || "[]").filter((i: string) => !SMALL_TALK.includes(i)))].map((i) => INTENT[i] || i).join(", ");
    return { langs, its, outcome: (OUTCOME[c.outcome] || [c.outcome])[0], reason: c.escalation_reason ? REASON[c.escalation_reason] || c.escalation_reason : "" };
  };
  const shown = calls.filter((c) => (filter === "All" || c.outcome === filter.toLowerCase())
    && (!q || `${Object.values(describe(c)).join(" ")} ${c.customer_ref || ""} ${c.caller_masked} ${c.call_id}`.toLowerCase().includes(q.toLowerCase())));
  async function addSamples() {
    setSample("Starting…");
    try { await runSampleCalls((n) => { setSample(`Call ${n} of ${SAMPLE_COUNT}…`); refreshRef.current(); }); setSample(null); } catch { setSample("Sample calls failed. Is the server running?"); setTimeout(() => setSample(null), 4000); }
    refreshRef.current();
  }
  function exportCsv() {
    const head = ["call_id", "started", "caller", "customer", "languages", "intents", "outcome", "transfer_reason", "turns", "blocked", "avg_turn_ms"];
    // A leading quote stops spreadsheet apps from running a value as a formula.
    const cell = (v: unknown) => { const t = String(v ?? ""); return `"${(/^[=+\-@]/.test(t) ? "'" + t : t).replace(/"/g, '""')}"`; };
    const lines = shown.map((c) => { const d = describe(c); return [c.call_id, new Date(c.started_at * 1000).toISOString(), c.caller_masked, c.customer_ref, d.langs, d.its, d.outcome, d.reason, c.turns, c.control_blocks, c.avg_turn_ms].map(cell).join(","); });
    const url = URL.createObjectURL(new Blob(["\ufeff" + [head.join(","), ...lines].join("\r\n")], { type: "text/csv" }));
    Object.assign(document.createElement("a"), { href: url, download: "au-vaani-calls.csv" }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  const count = (k: string) => (k === "All" ? calls.length : calls.filter((c) => c.outcome === k.toLowerCase()).length);

  return (
    <Shell active="/dashboard" title="Dashboard" sub="Every call leaves a record. Only masked values are stored."
      actions={<>
        <span id="updated" className="hidden md:inline"><Status plain tone={ok === null ? "neutral" : ok ? "ok" : "bad"} pulse={!!ok}>{ok === false ? "Server not reachable" : updated ? `Updated ${updated}` : "Connecting…"}</Status></span>
        <button id="samples" onClick={addSamples} disabled={sample !== null} className={btn.secondary}><PlayCircle className="size-4" />{sample ?? "Run sample calls"}</button>
      </>}>
      <main className="scroll-thin flex-1 overflow-auto">
        <div className="mx-auto max-w-[1360px] px-4 pt-6 pb-16 sm:px-6">
          {s && calls.length === 0 && (
            <div className="mb-6 flex flex-wrap items-center gap-5 rounded-xl bg-[#fff6e6] px-5 py-4"><Vaani mood={sample ? "thinking" : "asleep"} size={104} />
              <p className="mr-auto max-w-[640px] text-[15px] text-fg"><span className="font-semibold">Nothing here yet.</span> Make a call, or run {SAMPLE_COUNT} scripted ones through the real engine to see what this page looks like in use.</p>
              <button onClick={addSamples} disabled={sample !== null} className={btn.primary}>{sample ?? "Run sample calls"}</button>
            </div>
          )}

          {/* metrics */}
          <div aria-busy={!s} className="grid grid-cols-2 overflow-hidden rounded-lg border border-line aria-busy:animate-pulse md:grid-cols-3 xl:grid-cols-6 [&>*]:-mt-px [&>*]:-ml-px [&>*]:border-t [&>*]:border-l [&>*]:border-line">
            <Metric hue="money" label="Resolved by Vaani" value={s?.total_calls ? `${s.containment_pct}%` : "–"} sub={s ? `of ${s.total_calls} finished call${s.total_calls === 1 ? "" : "s"}` : ""} />
            <Metric hue="products" label="Calls completed" value={s?.total_calls ?? "–"} />
            <Metric hue="cards" label="Warm transfers" value={s?.transferred ?? "–"} />
            <Metric hue="safety" label="Blocked by control layer" value={s?.control_blocks ?? "–"} tone={s?.control_blocks ? "text-bad" : ""} />
            <Metric hue="people" label="Avg turns per call" value={s?.avg_turns ?? "–"} />
            <Metric hue="brand" label="Backend time per turn" value={s?.avg_turn_ms ? `${s.avg_turn_ms} ms` : "–"} />
          </div>

          {/* effort */}
          <Heading title="Agent effort saved" note="Estimate" />
          <div className="grid grid-cols-2 overflow-hidden rounded-lg border border-line md:grid-cols-5 [&>*]:-mt-px [&>*]:-ml-px [&>*]:border-t [&>*]:border-l [&>*]:border-line">
            <Metric hue="money" label="Agent minutes saved" value={e ? `${e.agent_minutes_saved_est} min` : "–"} />
            <Metric hue="products" label="Handled end to end" value={e?.handled_end_to_end ?? "–"} />
            <Metric hue="cards" label="Actions done and verified" value={e?.actions_completed_and_verified ?? "–"} />
            <Metric hue="people" label="Answers with a cited source" value={e?.kb_answers_with_citation ?? "–"} />
            <Metric hue="brand" label="Transfers with summary" value={e?.warm_transfers_with_summary ?? "–"} sub={e ? `${e.transfers_already_verified} already verified` : ""} />
          </div>
          {e && (
            <p className="mt-2.5 text-[12px] leading-relaxed text-fg-3">
              {e.handled_end_to_end} resolved calls × {a.agent_aht_min} min average handle time + {e.warm_transfers_with_summary} warm transfers × {a.handoff_saved_min} min saved by not re-verifying or re-explaining.
              Both figures are assumptions; set <code className="font-mono text-fg-2">AGENT_AHT_MIN</code> and <code className="font-mono text-fg-2">HANDOFF_SAVED_MIN</code> to the bank's own.
            </p>
          )}

          {/* charts */}
          <div className="mt-10 grid gap-x-12 gap-y-10 lg:grid-cols-2">
            <section><h2 className="mb-3 text-[18px] font-semibold">Calls and how they ended</h2><CallsOverTime calls={calls} /></section>
            <section><h2 className="mb-3 text-[18px] font-semibold">Backend reply time</h2><ReplyTime calls={calls} /></section>
          </div>

          {/* breakdowns */}
          <Heading title="Breakdown" />
          <div className="grid overflow-hidden rounded-lg border border-line sm:grid-cols-2 xl:grid-cols-4 [&>*]:-mt-px [&>*]:-ml-px [&>*]:border-t [&>*]:border-l [&>*]:border-line">
            <Bars title="What callers asked for" data={intents} labels={INTENT} />
            <Bars title="Why calls were transferred" data={s?.escalation_reasons ?? {}} labels={REASON} />
            <Bars title="What the control layer refused" data={s?.block_reasons ?? {}} labels={{}} />
            <Bars title="Languages" data={s?.languages ?? {}} labels={LANG} />
          </div>

          {/* calls */}
          <div className="mt-10 mb-1 flex flex-wrap items-center gap-x-6 border-b border-line">
            <h2 className="pb-2 text-[18px] font-semibold">Calls</h2>
            <div className="flex gap-4">
              {FILTERS.map((f) => (
                <button key={f} onClick={() => setFilter(f)}
                  className={cx("-mb-px border-b-2 pb-2.5 text-[13px] transition-colors", f === filter ? "border-brand font-medium text-fg" : "border-transparent text-fg-3 hover:text-fg-2")}>
                  {f} <span className="tnum text-fg-3">{count(f)}</span>
                </button>
              ))}
            </div>
            <div className="ml-auto flex items-center gap-2 pb-2">
              <label className="flex h-8 items-center gap-2 rounded-lg border border-line-2 px-2.5 focus-within:border-brand"><Search className="size-3.5 text-fg-3" /><input value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search calls" placeholder="Search calls" className="w-36 bg-transparent text-[13px] placeholder:text-fg-3 focus:outline-none" /></label>
              <button onClick={exportCsv} disabled={!shown.length} className={btn.ghost}><Download className="size-3.5" />Export CSV</button>
            </div>
          </div>
          <div className="overflow-x-auto"><table className="calls w-full text-left text-[13px]">
            <thead>
              <tr className="text-[12px] text-fg-3">
                {["Started", "Caller", "Customer", "Languages", "Intents", "Outcome", "Turns", ""].map((h, i) => <th key={i} className={cx("py-2 pr-4 font-normal whitespace-nowrap", h === "Turns" && "text-right")}>{h}</th>)}
              </tr>
            </thead>
            <tbody>
              {shown.length === 0 && <tr><td colSpan={8} className="border-t border-line py-12 text-center text-fg-3">{calls.length ? "No calls match. Clear the search or pick another tab." : "No calls yet."}</td></tr>}
              {shown.map((c) => {
                const tone = (OUTCOME[c.outcome] || ["", "neutral"])[1];
                const { langs, its, outcome: o, reason } = describe(c);
                return (
                  <tr key={c.call_id} data-id={c.call_id} onClick={() => setSelected(c.call_id)} tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter") setSelected(c.call_id); }}
                    className={cx("row group cursor-pointer border-t border-line align-top transition-colors hover:bg-subtle", c.call_id === selected && "bg-subtle")}>
                    <td className="tnum py-3 pr-4 font-mono text-[12px] whitespace-nowrap text-fg-3">{when(c.started_at)}</td>
                    <td className="tnum py-3 pr-4 font-mono text-[12px] whitespace-nowrap">{c.caller_masked}</td>
                    <td className="py-3 pr-4 whitespace-nowrap">{c.customer_ref || <span className="text-fg-3">Not verified</span>}</td>
                    <td className="py-3 pr-4 text-fg-2">{langs || "–"}</td>
                    <td className="max-w-[280px] py-3 pr-4 text-fg-2">{its || "–"}</td>
                    <td className="py-3 pr-4">
                      <Status tone={tone}>{o}</Status>
                      {reason && <p className="mt-0.5 text-[12px] text-fg-3">{reason}</p>}
                    </td>
                    <td className="tnum py-3 pr-4 text-right font-mono text-[12px]">{c.turns ?? 0}</td>
                    <td className="py-3 text-right"><ChevronRight className="inline size-4 text-fg-3 transition-transform group-hover:translate-x-0.5 group-hover:text-fg" /></td>
                  </tr>
                );
              })}
            </tbody>
          </table></div>
        </div>
      </main>

      <StickerToast id={sticker} left={MISSIONS.length - doneMissions().length} onDone={() => setSticker(null)} />

      {/* audit trail drawer */}
      <div onClick={() => setSelected(null)} className={cx("fixed inset-0 z-40 bg-fg/[0.06] transition-opacity duration-200", selected ? "opacity-100" : "pointer-events-none opacity-0")} />
      <aside aria-hidden={!selected} inert={!selected} aria-label="Audit trail"
        className={cx("fixed top-0 right-0 bottom-0 z-50 flex w-full max-w-[520px] flex-col border-l border-line bg-bg transition-transform duration-300 ease-out",
          selected ? "translate-x-0 shadow-pop" : "translate-x-full")}>
        <div className="flex h-12 shrink-0 items-center gap-3 border-b border-line px-5">
          <span className="text-[13px] font-medium">Audit trail</span>
          <span className="truncate font-mono text-[12px] text-fg-3">{selected}</span>
          <button onClick={() => setSelected(null)} aria-label="Close" className="ml-auto grid size-7 place-items-center rounded-md text-fg-3 hover:bg-muted hover:text-fg"><X className="size-4" /></button>
        </div>
        <div id="detail" className="scroll-thin flex-1 overflow-auto px-5 py-4">
          {detail && (!selected || selected === detail.call?.call_id) ? (
            <>
              <div className="mb-4 flex flex-wrap items-center gap-x-4 gap-y-1">
                <span className="font-display text-[19px] font-semibold">{detail.call.customer_ref || "Not verified"}</span>
                <Status tone={(OUTCOME[detail.call.outcome] || ["", "neutral"])[1]}>{(OUTCOME[detail.call.outcome] || [detail.call.outcome])[0]}</Status>
              </div>
              <dl className="mb-5 grid grid-cols-3 gap-x-4 gap-y-3 rounded-lg bg-subtle px-4 py-3.5 text-[13px]">
                {([["Called from", detail.call.caller_masked], ["Started", when(detail.call.started_at)], ["Length", duration(detail.call)], ["Turns", detail.call.turns ?? 0], ["Refused", detail.call.control_blocks ?? 0],
                  ["Languages", JSON.parse(detail.call.languages || "[]").map((l: string) => LANG[l] || l).join(", ") || "–"]] as [string, ReactNode][]).map(([k, v]) => <div key={k}><dt className="text-[12px] text-fg-3">{k}</dt><dd className="tnum font-medium">{v}</dd></div>)}
              </dl>
              <TransferSummary json={detail.call.summary} />
              <div className="mb-3 flex items-center justify-between gap-3">
                <Segmented label="What to show" value={view} onChange={setView} options={[["talk", "Conversation"], ["all", "Every decision"]]} />
                <span className="tnum text-[12.5px] text-fg-3">{detail.events.filter(inView).length} of {detail.events.length} events</span>
              </div>
              <ol>
                {detail.events.filter(inView).map((ev: any, i: number) => {
                  const p = provenance(ev);
                  const blocked = ev.status === "blocked";
                  const said = ev.kind === "bot" || ev.kind === "caller";
                  return (
                    <li key={i} className={cx("grid grid-cols-[52px_72px_1fr] gap-2 border-l-2 py-1.5 pl-2 text-[12.5px]", blocked ? "border-bad" : "border-transparent")}>
                      <time className="tnum pt-px font-mono text-[11px] text-fg-3">+{(ev.ts - detail.events[0].ts).toFixed(1)}s</time>
                      <span className={cx("pt-px text-[12px]", blocked ? "text-bad" : said ? "font-medium text-fg" : "text-fg-3")}>{KIND[ev.kind] || ev.kind}</span>
                      <div className="min-w-0">
                        <p className={cx("leading-snug", blocked ? "font-medium text-bad" : said ? "text-fg" : "text-fg-2")}>{blocked && "Blocked: "}{ev.kind === "nlu" && ev.detail?.confidence != null ? `${intentName(ev.label)}, ${Math.round(ev.detail.confidence * 100)}% sure` : ev.label}</p>
                        {p && <p className="mt-0.5 font-mono text-[11px] leading-snug text-fg-3">{p}</p>}
                      </div>
                    </li>
                  );
                })}
              </ol>
            </>
          ) : <p className="py-16 text-center text-[13px] text-fg-3">Loading…</p>}
        </div>
      </aside>
    </Shell>
  );
}

/** What the agent was given when the call was handed over. */
function TransferSummary({ json }: { json?: string | null }) {
  const t = JSON.parse(json || "{}");
  if (!t.who) return null;
  return (
    <dl className="mb-5 grid grid-cols-[92px_1fr] gap-x-3 gap-y-1.5 rounded-lg border border-line-2 px-4 py-3.5 text-[13px]">
      <dt className="col-span-2 mb-0.5 font-medium">Summary given to the agent</dt>
      <dt className="text-fg-3">Who</dt><dd>{t.who}</dd><dt className="text-fg-3">Needs</dt><dd>{t.need}</dd>
      <dt className="text-fg-3">Already done</dt><dd>{(t.done ?? []).map((d: string) => <div key={d}>{d}</div>)}</dd><dt className="text-fg-3">Why</dt><dd>{t.why_transferred}</dd>
    </dl>
  );
}

function Heading({ title, note }: { title: string; note?: string }) {
  return (
    <div className="mt-10 mb-3 flex items-baseline gap-2">
      <h2 className="text-[18px] font-semibold">{title}</h2>
      {note && <span className="text-[12px] text-fg-3">{note}</span>}
    </div>
  );
}

const HUE: Record<string, string> = { money: "bg-money", products: "bg-products", cards: "bg-cards", safety: "bg-safety", people: "bg-people", brand: "bg-brand" };
function Metric({ label, value, sub, tone, hue }: { label: string; value: ReactNode; sub?: string; tone?: string; hue: string }) {
  return (
    <div className="relative flex flex-col gap-1.5 px-4 pt-5 pb-4 transition-colors hover:bg-subtle">
      <i aria-hidden className={cx("absolute inset-x-0 top-0 block h-[3px]", HUE[hue])} />
      <p className="text-[13px] text-fg-2">{label}</p>
      <p className={cx("tnum trim mt-1.5 mb-1 font-display text-[28px] leading-none font-semibold", tone)}>{typeof value === "string" || typeof value === "number" ? <CountUp text={String(value)} /> : value}</p>
      {sub && <p className="text-[12px] text-fg-3">{sub}</p>}
    </div>
  );
}

function Bars({ title, data, labels }: { title: string; data: Record<string, number>; labels: Record<string, string> }) {
  const [grown, setGrown] = useState(false);
  useEffect(() => { const id = requestAnimationFrame(() => setGrown(true)); return () => cancelAnimationFrame(id); }, []);
  const entries = Object.entries(data).sort((x, y) => y[1] - x[1]).slice(0, 7);
  const max = Math.max(1, ...entries.map(([, v]) => v));
  return (
    <div className="px-4 py-4">
      <p className="mb-3 text-[13px] font-medium">{title}</p>
      {entries.length === 0 ? <p className="py-6 text-[13px] text-fg-3">No data yet.</p> : (
        <div className="space-y-2.5">
          {entries.map(([k, v]) => (
            <div key={k} className="grid grid-cols-[minmax(0,1fr)_32px] items-center gap-x-3 gap-y-1">
              <span className="truncate text-[12.5px] text-fg-2">{labels[k] || k}</span>
              <span className="tnum text-right font-mono text-[12px]">{v}</span>
              <div className="col-span-2 h-1 rounded-full bg-muted">
                <div className="h-full rounded-full bg-s1 transition-[width] duration-700 ease-out" style={{ width: grown ? `${(100 * v) / max}%` : 0 }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
