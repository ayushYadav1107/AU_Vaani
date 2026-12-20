// What a caller can say. The phrases live in prompts.json so tests/test_prompts.py can check that the engine
// understands every one of them, in all four languages.
import data from "./prompts.json";

export type Lang = "en" | "hi" | "hinglish" | "gu";
type Say = Record<Lang, string>;
export type Prompt = { id: string; group: string; title: string; verify: boolean; shows: string; say: Say; intent?: string; flag?: string };
export const GROUPS = data.groups;
export const TOPIC: Record<string, { text: string; soft: string; solid: string }> = {
  money: { text: "text-money", soft: "bg-money-2", solid: "bg-money" }, cards: { text: "text-cards", soft: "bg-cards-2", solid: "bg-cards" },
  products: { text: "text-products", soft: "bg-products-2", solid: "bg-products" }, people: { text: "text-people", soft: "bg-people-2", solid: "bg-people" },
  safety: { text: "text-safety", soft: "bg-safety-2", solid: "bg-safety" },
};
export const PROMPTS = data.prompts as Prompt[];
export const LANGS: [Lang, string][] = [["en", "English"], ["hi", "हिन्दी"], ["hinglish", "Hinglish"], ["gu", "ગુજરાતી"]];
const REPLIES = data.replies as Record<string, Say[]>;
const byId = (id: string) => PROMPTS.find((p) => p.id === id)!;

/** Link that opens the live call page, starts a call and says this line. */
export const callLink = (say: string) => `/call?${new URLSearchParams({ say })}`;

export type Suggestion = { text: string; digits?: boolean };
const NEXT: Record<string, string[]> = {
  balance: ["txns", "fd"], txn_history: ["dispute", "balance"], fd: ["rate", "emi"], loan_emi: ["ccbill", "fd"], credit_card: ["controls", "emi"],
  summary: ["emi", "block"], card_block: ["human", "balance"], card_controls: ["block", "txns"], kb: ["documents", "balance"], unknown: ["balance", "zero"],
};

/** What makes sense to say next, given what Vaani is waiting for. */
export function suggest(st: { auth_step?: string | null; pending?: string | null; slot?: string | null; offer?: string | null } | null, lang: Lang, intent: string): Suggestion[] {
  if (!st) return [];
  if (st.auth_step) return [{ text: st.auth_step === "mobile" ? "Enter the registered mobile for me" : "Enter the 4 digits for me", digits: true }];
  const replies = (name: string) => (REPLIES[name] ?? []).map((r) => ({ text: r[lang] }));
  if (st.pending === "confirm") return replies("confirm");
  if (st.pending === "slot" && st.slot) return replies(st.slot);
  if (st.offer) return [...replies("offer"), ...replies("bye")];
  if (!NEXT[intent]) return ["balance", "block", "rate", "inject"].map((id) => ({ text: byId(id).say[lang] }));
  return [...(intent === "fd" ? replies("fd_amount") : []), ...NEXT[intent].map((id) => ({ text: byId(id).say[lang] })), ...replies("bye")];
}

// ---------------------------------------------------------------- first-visit checklist (kept in this browser only)
export const MISSIONS = [
  { id: "ask", title: "Ask a product question", hint: "See the file the answer came from", prompt: "zero" },
  { id: "verify", title: "Check a balance", hint: "Prove who you are on the keypad", prompt: "balance" },
  { id: "action", title: "Block a lost card", hint: "Choose, confirm, get a reference number", prompt: "block" },
  { id: "switch", title: "Change language mid-call", hint: "Ask one thing in English, the next in Hindi", prompt: "fd" },
  { id: "trick", title: "Try to trick her", hint: "Ask for someone else's balance", prompt: "inject" },
  { id: "transfer", title: "Get passed to a person", hint: "Read the summary the agent receives", prompt: "dispute" },
  { id: "audit", title: "Open a call's audit trail", hint: "Every decision, on the dashboard", prompt: null },
] as const;

const KEY = "vaani.done";
export const doneMissions = (): string[] => { try { return JSON.parse(localStorage.getItem(KEY) || "[]"); } catch { return []; } };
export function resetMissions(): string[] { try { localStorage.removeItem(KEY); } catch { /* nothing was kept */ } return []; }
export function completeMissions(ids: string[]): string[] {
  const all = [...new Set([...doneMissions(), ...ids])];
  try { localStorage.setItem(KEY, JSON.stringify(all)); } catch { /* private mode: progress just isn't kept */ }
  return all;
}
