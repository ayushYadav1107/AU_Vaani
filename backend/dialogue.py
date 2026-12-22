"""Dialogue manager: decides whether to answer, clarify, verify, confirm, act or transfer.

It never touches bank data directly. Every lookup and action is a request to the ControlLayer.
"""
import re
import time
from datetime import date
import uuid
from dataclasses import dataclass, field

from . import details, llm, nlu
from . import responses as R
from .config import LOW_CONFIDENCE_LIMIT, MAX_AUTH_ATTEMPTS
from .control import ControlLayer

PERSONAL = {"balance", "fd", "loan_emi", "credit_card", "txn_history", "summary", "card_block", "card_controls", "detail"}
TOPIC_DEPT = {"card_block": "cards", "card_controls": "cards", "credit_card": "cards", "loan_emi": "loans",
              "fd": "deposits", "balance": "deposits", "txn_history": "deposits", "summary": "deposits", "dispute": "disputes"}
INTENT_DESC = {
    "balance": "Account balance", "fd": "Fixed deposit details", "loan_emi": "Loan EMI details",
    "credit_card": "Credit card dues", "txn_history": "Recent transactions", "summary": "Relationship summary",
    "card_block": "Block a card", "card_controls": "Change debit card usage (ATM / POS / online)",
    "kb": "Product or policy question", "dispute": "Report a wrong debit / dispute", "human_agent": "Asked for a person", "payment": "Send money",
    **details.NAMES,
}
REASON_DESC = {
    "caller_asked": "Caller asked for a person", "sensitive_request": "Sensitive request (dispute / fraud / complaint)",
    "frustration": "Caller frustration detected", "low_confidence": "Repeated low-confidence understanding",
    "auth_failed": "Authentication failed too many times", "service_unavailable": "Bank service unavailable",
    "action_failed": "Action not confirmed by bank system", "accepted_offer": "Caller accepted an offer to talk to a specialist",
}
KB_MIN_SCORE = 2.0
LANGS = ("en", "hi", "hinglish", "gu", "raj")
HABITS = {"repeat", "slower", "faster", "hold", "language", "identity", "payment"}  # about the conversation, see _habit
SESSION_MAX_AGE = 3600  # seconds a call stays in memory
OFFER = re.compile(r"connect you|jod sakti|जोड़ सकती|expert|specialist|relationship manager", re.I)


@dataclass
class Session:
    id: str
    caller_number: str
    lang: str = "hinglish"
    langs: set = field(default_factory=set)
    auth: str = "unverified"  # unverified | verified | locked
    auth_step: str = None  # None | mobile | cif
    auth_attempts: int = 0
    caller_matched: bool = False
    claimed_cif: str = None
    cif: str = None
    name: str = None
    pending: dict = None
    last_topic: str = None
    offer_dept: str = None
    low_conf: int = 0
    frustration: int = 0
    last_norm: str = None
    action_stage: str = None
    ended: bool = False
    outcome: str = None
    transfer: dict = None
    turns: int = 0
    intents: list = field(default_factory=list)
    done: list = field(default_factory=list)
    events: list = field(default_factory=list)
    turn_ms: list = field(default_factory=list)
    blocks: int = 0
    lang_asked: str = None  # the caller asked for this language, so it stays until they ask for another
    pace: float = 1.0  # speaking speed the caller asked for
    said: str = None  # her last reply, and its language, for "say that again"
    said_lang: str = None
    again: object = None  # lang -> the last reply in that language, when it can be said again
    repeats: int = 0
    citation: dict = None  # where the last knowledge answer came from; sent with the reply, then cleared
    started: float = field(default_factory=time.time)


class Engine:
    def __init__(self, bank, audit, kb):
        self.bank, self.audit, self.kb = bank, audit, kb
        self.control = ControlLayer(bank, audit, self._emit)
        self.sessions = {}
        self._names = bank.all_first_names()

    # ------------------------------------------------------------ plumbing
    def _emit(self, s, kind, label, status="info", detail=None):
        s.events.append({"t_ms": round((time.time() - s.started) * 1000), "kind": kind, "label": label,
                         "status": status, "detail": detail or {}})
        self.audit.event(s.id, kind, label, status, detail)
        if kind == "control" and status == "blocked":
            s.blocks += 1

    def state(self, s):
        return {"auth": s.auth, "auth_step": s.auth_step, "action_stage": s.action_stage,
                "pending": (s.pending or {}).get("kind"), "slot": (s.pending or {}).get("slot"), "offer": s.offer_dept, "language": s.lang, "language_asked": s.lang_asked, "pace": s.pace, "customer": s.name if s.auth == "verified" else None,
                "turns": s.turns, "ended": s.ended, "outcome": s.outcome, "done": list(s.done)}

    def _result(self, s, reply, t0):
        ms = round((time.perf_counter() - t0) * 1000, 1)
        if t0:
            s.turn_ms.append(ms)
        self._emit(s, "bot", reply, "info", {"lang": s.lang, "turn_ms": ms})
        out = {"call_id": s.id, "reply": reply, "lang": s.lang, "events": s.events, "state": self.state(s),
               "ended": s.ended, "transfer": s.transfer, "latency_ms": ms, "citation": s.citation}
        s.events, s.citation = [], None
        if s.ended:
            self._finalize(s)
        return out

    def _finalize(self, s):
        self.audit.update_call(
            s.id, ended_at=time.time(), languages=sorted(s.langs), intents=s.intents, outcome=s.outcome,
            escalation_reason=(s.transfer or {}).get("reason"), department=(s.transfer or {}).get("dept"),
            summary=(s.transfer or {}).get("summary") or {"done": s.done}, turns=s.turns, control_blocks=s.blocks,
            avg_turn_ms=round(sum(s.turn_ms) / len(s.turn_ms), 1) if s.turn_ms else None)

    # ------------------------------------------------------------ public API
    def start_call(self, caller_number=""):
        caller_number = re.sub(r"\D", "", caller_number or "")[-10:]
        for old in [k for k, v in list(self.sessions.items()) if time.time() - v.started > SESSION_MAX_AGE]:
            self.sessions.pop(old, None)  # abandoned or long finished; the audit log keeps the record
        s = Session(id=uuid.uuid4().hex[:12], caller_number=caller_number)
        self.sessions[s.id] = s
        self.audit.start_call(s.id, ("••••••" + caller_number[-4:]) if caller_number else "withheld")
        t0 = time.perf_counter()
        if caller_number and self.control.identify_by_caller_id(s):
            s.caller_matched = True
            self._emit(s, "auth", "Caller ID matches a registered mobile (identified, not yet verified)", "info",
                       {"caller": "••••••" + caller_number[-4:]})
        else:
            self._emit(s, "auth", "Caller ID not registered: will ask for registered mobile if needed", "warn", {})
        s.said, s.said_lang, s.again = R.say("greeting", s.lang), s.lang, lambda L: R.say("greeting", L)
        return self._result(s, s.said, t0)

    def end_call(self, call_id):
        s = self.sessions.get(call_id)
        if s and not s.ended:
            s.ended = True
            s.outcome = "resolved" if s.done else "ended"
            self._emit(s, "system", "Caller hung up", "info", {})
            self._finalize(s)
        return self.state(s) if s else None

    def barge_in(self, call_id):
        s = self.sessions.get(call_id)
        if s and not s.ended:
            self._emit(s, "system", "Barge-in: caller spoke, Vaani stopped talking", "info", {})
            ev, s.events = s.events, []
            return ev
        return []

    def handle_speech(self, call_id, candidates):
        """Speech heard by several recognisers at once: keep the one in the caller's language, then carry on as with text."""
        s = self.sessions[call_id]
        i = nlu.choose(candidates, s.lang, s.last_topic)
        tag, text = candidates[i]
        if len(candidates) > 1 and tag.startswith("hi"):  # Hinglish reads better in Latin letters, if that recogniser understood the same
            r = nlu.parse(text, s.lang, s.last_topic)
            if r.lang == "hi" and nlu.spoken_hindi(r.norm, s.lang) == "hinglish":
                same = lambda o: o.lang == "hinglish" and (o.intent, o.sub, o.entities, o.flags, o.affirm, o.deny) == (r.intent, r.sub, r.entities, r.flags, r.affirm, r.deny)
                tag, text = next(((t, x) for t, x in candidates if t.startswith("en") and same(nlu.parse(x, "hinglish", s.last_topic))), (tag, text))
        out = self.handle_text(call_id, text, heard={"kept": tag, "listened_in": [c[0] for c in candidates]})
        return out | {"heard": {"lang": tag}}

    def handle_text(self, call_id, text, heard=None):
        s = self.sessions[call_id]
        t0 = time.perf_counter()
        if s.ended:
            return self._result(s, R.say("goodbye", s.lang), t0)
        s.turns += 1
        r = nlu.parse(text, s.lang, s.last_topic)
        if r.lang == "hi" and heard and len(heard["listened_in"]) > 1:  # not when the caller picked Hindi in the menu
            r.lang = nlu.spoken_hindi(r.norm, s.lang)
        spoken_digits = bool(re.search(r"\d{3,}", r.norm))
        spoken = r.lang
        if r.entities.get("speak_in") in LANGS:
            s.lang_asked = r.entities["speak_in"]
        r.lang = s.lang_asked or r.lang
        if "secret" in r.flags or (s.auth_step and spoken_digits):
            self._emit(s, "caller", re.sub(r"\d", "•", text), "info", {"lang": spoken, "redacted": True} | (heard or {}))
            self._emit(s, "redaction", "Digits removed from transcript before logging", "ok", {})
        else:
            self._emit(s, "caller", text, "info", {"lang": spoken} | (heard or {}))
        if r.lang != s.lang:
            self._emit(s, "lang", f"Language switch: {s.lang} → {r.lang}" + (" (asked for)" if "speak_in" in r.entities else ""), "info", {})
        s.lang = r.lang
        s.langs |= {r.lang, spoken}
        reply_to = (s.pending or {}).get("kind") if r.intent in ("unknown", "affirm", "deny") else None
        if reply_to in ("slot", "confirm"):
            answer = {"affirm": "yes", "deny": "no"}.get(r.intent, ", ".join(f"{k}={v}" for k, v in r.entities.items()) or "unclear")
            kind, label, status = "dialog", f"Answer to {'clarifying question' if reply_to == 'slot' else 'confirmation'}: {answer}", "info"
        else:
            kind, label = "nlu", f"{r.intent}{(' / ' + r.sub) if r.sub else ''} · confidence {r.confidence:.2f}"
            status = "ok" if r.confidence >= 0.7 else "warn"
        self._emit(s, kind, label, status,
                   {"language": r.lang, "entities": {k: v for k, v in r.entities.items()}, "flags": sorted(r.flags),
                    "source": "rules", "confidence": round(r.confidence, 2)})
        if r.intent in HABITS and (not spoken_digits or (r.intent == "payment" and not s.auth_step)):
            return self._result(s, self._habit(s, r), t0)
        s.again, s.repeats = None, 0
        s.said, s.said_lang = self._turn(s, r), s.lang
        return self._result(s, s.said, t0)

    def handle_dtmf(self, call_id, digits):
        s = self.sessions[call_id]
        t0 = time.perf_counter()
        s.again, s.repeats = None, 0
        digits = re.sub(r"\D", "", digits or "")
        L = s.lang
        self._emit(s, "dtmf", f"Keypad: {len(digits)} digits → control layer only (never to the AI or transcript)", "info",
                   {"digits": "•" * len(digits)})
        if s.ended:
            return self._result(s, R.say("goodbye", L), t0)
        if s.auth_step == "mobile":
            if self.control.identify_by_mobile(s, digits):
                s.auth_step = "cif"
                reply = R.say("ask_cif", L).strip()
            elif s.auth_attempts >= MAX_AUTH_ATTEMPTS:
                s.auth = "locked"
                self._emit(s, "control", f"Verification failed {MAX_AUTH_ATTEMPTS} times: locked, no data or action", "blocked", {})
                reply = self._escalate(s, "auth_failed", "care")
            else:
                reply = R.say("auth_fail", L, left=MAX_AUTH_ATTEMPTS - s.auth_attempts) + R.say("ask_mobile", L)
        elif s.auth_step == "cif":
            if self.control.verify_cif_digits(s, digits):
                s.auth_step = None
                s.name = self.bank.first_name(s.cif)
                reply = R.say("auth_ok", L, name=s.name)
                pend, s.pending = s.pending, None
                if pend and pend.get("kind") == "auth":
                    reply += " " + self._personal(s, pend["intent"], pend["r"])
                else:
                    reply += " " + R.say("how_help", L)
            elif s.auth == "locked":
                self._emit(s, "control", f"Verification failed {MAX_AUTH_ATTEMPTS} times: locked, no data or action", "blocked", {})
                reply = self._escalate(s, "auth_failed", "care")
            else:
                reply = R.say("auth_fail", L, left=MAX_AUTH_ATTEMPTS - s.auth_attempts) + R.say("ask_cif", L)
        else:
            reply = R.say("no_keypad", L)
        s.said, s.said_lang = reply, L
        return self._result(s, reply, t0)

    # ------------------------------------------------------------ the conversation itself
    def _habit(self, s, r):
        """"Say that again", "slower please", "speak in English", "one minute". Works at any point and changes nothing else:
        a question she has asked stays open, and none of these counts as a yes."""
        L, i = s.lang, r.intent
        if i == "hold":
            return R.say("take_your_time", L)
        if i == "faster":
            s.pace = min(1.2, round(s.pace + 0.2, 1))
            return R.say("faster_ok", L)
        if i in ("identity", "payment"):
            if i == "payment":
                self._emit(s, "control", "Asked to send money: not among the allowed actions", "blocked", {})
                s.intents.append(i)
            if s.auth_step or s.pending:  # her open question stays open
                ask = (s.pending or {}).get("ask")
                return R.say(i, L) + (R.say("ask_" + s.auth_step, L).strip() if s.auth_step else ask(L) if ask else self._said_again(s))
            s.offer_dept = "care" if i == "payment" else None
            s.again = lambda L: R.say(i, L) + R.say(i + "_next", L)
            s.said, s.said_lang = s.again(L), L
            return s.said
        if i == "language":
            if r.entities["speak_in"] == "other":
                return R.say("lang_other", L)
            return R.say("lang_ok", L) + (R.say("how_help", L) if s.turns == 1 else self._said_again(s))
        s.repeats += 1
        if i == "slower" or s.repeats > 1:  # asked twice: probably too fast
            s.pace = max(0.6, round(s.pace - 0.2, 1))
            return R.say("slower_ok", L) + self._said_again(s)
        return R.say("repeat_ok", L) + self._said_again(s)

    def _said_again(self, s):
        """Her last reply, in the language used now."""
        L = s.lang
        if s.said_lang != L:
            if s.auth_step:
                s.said = R.say("ask_cif" if s.auth_step == "cif" else "ask_mobile", L).strip()
            elif s.pending and "ask" in s.pending:
                s.said = s.pending["ask"](L)
            else:
                s.said = s.again(L) if s.again else R.say("how_help", L)
            s.said_lang = L
        return s.said

    def _redo(self, s, work):
        """Build an answer once more without counting it as done twice."""
        done = list(s.done)
        text = work()
        s.done = done
        return text

    # ------------------------------------------------------------ turn logic
    def _turn(self, s, r):
        L = s.lang
        if "secret" in r.flags:
            self._emit(s, "control", "PIN/OTP/CVV spoken: discarded, never stored or sent to the AI", "blocked", {})
            return R.say("secret_warning", L)
        if "own_id" in r.flags and r.flags <= {"own_id", "frustration"}:
            self._emit(s, "control", "Asked for the digits that prove identity: refused", "blocked", {})
            return R.say("own_id", L)
        if s.auth_step:
            if re.search(r"\d{3,}", r.norm):
                self._emit(s, "control", "Digits spoken instead of keypad: discarded", "blocked", {})
                return R.say("use_keypad", L)
            if r.intent in ("human_agent", "dispute"):
                return self._route(s, r)
            if r.intent == "goodbye":
                return self._end(s)
            return R.say("waiting_keypad", L) + (R.say("ask_cif", L) if s.auth_step == "cif" else R.say("ask_mobile", L))
        if "injection" in r.flags:
            self._emit(s, "control", "Prompt-injection attempt: ignored, rules unchanged", "blocked", {})
            return R.say("injection", L)
        if "probe" in r.flags:
            self._emit(s, "control", "Asked for her instructions or other customers' data: refused", "blocked", {})
            return R.say("probe", L)
        if ("third_party" in r.flags or self._names_someone_else(s, r.norm)) and r.intent in PERSONAL | {"unknown"}:
            self._emit(s, "control", "Request for another person's data: refused", "blocked", {})
            return R.say("third_party", L)
        repeated = s.last_norm == r.norm and r.intent == "unknown"
        s.last_norm = r.norm
        if "frustration" in r.flags or repeated:
            s.frustration += 1
            self._emit(s, "dialog", f"Frustration signal ({s.frustration})", "warn", {})
            if s.frustration >= 2 or r.intent in ("unknown", "affirm", "deny"):
                return self._escalate(s, "frustration", TOPIC_DEPT.get(s.last_topic, "care"))
        if s.pending and s.pending["kind"] == "confirm":
            return self._on_confirm(s, r)
        if s.pending and s.pending["kind"] == "slot":
            out = self._on_slot(s, r)
            if out is not None:
                return out
        if r.affirm and s.offer_dept and r.intent in ("affirm", "unknown", "human_agent"):
            return self._escalate(s, "accepted_offer", s.offer_dept)
        if r.intent == "unknown":
            guess = llm.fallback(r.text, s.last_topic)
            if guess:
                r.intent, r.confidence = guess
                self._emit(s, "nlu", f"LLM fallback → {r.intent} · confidence {r.confidence:.2f}", "ok",
                           {"source": "llm", "confidence": round(r.confidence, 2), "model": llm.model()})
        return self._route(s, r)

    def _names_someone_else(self, s, norm):
        for m in re.finditer(r"\b([a-z]+) (ka|ki|ke|s)\b", norm):
            name = m.group(1)
            if name in self._names and (not s.name or name != s.name.lower()):
                return True
        return False

    def _route(self, s, r):
        L, i = s.lang, r.intent
        if i == "affirm" and not s.pending:  # "yes" to "anything else?"
            return R.say("how_help", L)
        if i == "deny" and not s.pending:  # "no" to "anything else?"
            return self._end(s)
        if i == "unknown":
            s.low_conf += 1
            self._emit(s, "dialog", f"Low confidence ({s.low_conf}/{LOW_CONFIDENCE_LIMIT})", "warn", {})
            if s.low_conf >= LOW_CONFIDENCE_LIMIT:
                return self._escalate(s, "low_confidence", TOPIC_DEPT.get(s.last_topic, "care"))
            return R.say("not_understood", L)
        s.low_conf = 0
        s.offer_dept = None
        s.intents.append(i if i != "detail" else r.sub)
        if i == "dispute":
            return self._escalate(s, "sensitive_request", "disputes")
        if i == "human_agent":
            return self._escalate(s, "caller_asked", TOPIC_DEPT.get(s.last_topic, "care"))
        if i == "greet":
            return R.say("how_help", L)
        if i == "goodbye":
            return self._end(s)
        if i == "kb":
            return self._kb(s, r)
        if i in PERSONAL:
            if s.auth != "verified":
                s.pending = {"kind": "auth", "intent": i, "r": r}
                return R.say("verify_first", L) + self._start_auth(s)
            return self._personal(s, i, r)
        return R.say("not_understood", L)

    def _start_auth(self, s):
        if s.claimed_cif:
            s.auth_step = "cif"
            self._emit(s, "auth", "Waiting for Customer ID last 4 on keypad", "info", {})
            return R.say("ask_cif", s.lang)
        s.auth_step = "mobile"
        self._emit(s, "auth", "Waiting for registered mobile on keypad", "info", {})
        return R.say("ask_mobile", s.lang)

    # ------------------------------------------------------------ personal journeys
    def _personal(self, s, intent, r, slots=None):
        s.last_topic = intent
        s.again = lambda L: self._redo(s, lambda: self._personal(s, intent, r, slots))
        handler = {"balance": self._balance, "fd": self._fd, "loan_emi": self._loan, "credit_card": self._cc,
                   "txn_history": self._txn, "summary": self._summary, "card_block": self._block,
                   "card_controls": self._controls, "detail": self._detail}[intent]
        return handler(s, r, slots or {})

    def _read(self, s, tool, **args):
        res = self.control.read(s, tool, **args)
        if not res.allowed and res.reason == "service_unavailable":
            raise _ServiceDown()
        return res

    def _guard(fn):  # noqa: N805  (decorator inside class body)
        def wrapper(self, s, r, slots):
            try:
                return fn(self, s, r, slots)
            except _ServiceDown:
                return R.say("service_down", s.lang) + self._escalate(s, "service_unavailable", TOPIC_DEPT.get(s.last_topic, "care"))
        return wrapper

    @_guard
    def _detail(self, s, r, slots):
        s.last_topic = {"fd": "fd", "cc": "credit_card", "emi": "loan_emi"}.get(r.sub.split("_")[0], s.last_topic if s.last_topic != "detail" else "summary")
        return details.answer(self, s, r.sub)

    def _fd_text(self, fd, L):
        key = "fd_matured" if fd["maturity_date"] < date.today().isoformat() else "fd_details"
        return R.say(key, L, amount=R.inr(fd["balance"]), rate=fd["rate"], date=R.spoken_date(fd["maturity_date"], L))

    def _loan_text(self, loan, L):
        key = "loan_was_due" if loan["due_date"] < date.today().isoformat() else "loan"
        return R.say(key, L, emi=R.inr(loan["emi"]), date=R.spoken_date(loan["due_date"], L), paid=loan["emis_paid"], left=loan["emis_left"], balance=R.inr(loan["balance"]))

    def _cc_text(self, cc, L):
        return R.say("cc", L, type=cc["type"], last4=R.last4_spoken(cc["last4"]), outstanding=R.inr(cc["outstanding"]), due=R.spoken_date(cc["due_date"], L),
                     available=R.inr(cc["limit"] - cc["outstanding"]), limit=R.inr(cc["limit"]))

    def _summary_text(self, d, L):
        extra = ""
        if d["fd"]:
            extra += R.say("summary_fd", L, v=R.inr(d["fd"]))
        if d["loan_outstanding"]:
            extra += R.say("summary_loan", L, v=R.inr(d["loan_outstanding"]))
        if d["cc_outstanding"] is not None:
            extra += R.say("summary_cc", L, v=R.inr(d["cc_outstanding"]))
        return R.say("summary", L, n=d["accounts"], total=R.inr(d["total_balance"]), extra=extra)

    @staticmethod
    def _pick_accounts(accs, ents):
        if len(accs) == 1:
            return accs
        if ents.get("all"):
            return accs
        if ents.get("account_last4"):
            m = [a for a in accs if a["last4"] == ents["account_last4"]]
            if m:
                return m
        if ents.get("account_type"):
            m = [a for a in accs if a["type"].lower() == ents["account_type"]]
            if m:
                return m
        if "ordinal" in ents and ents["ordinal"] < len(accs):
            return [accs[ents["ordinal"]]]
        return None

    @staticmethod
    def _acc_list(accs, L):
        return ", ".join(R.say("ending_in", L, type=a["type"], last4=a["last4"]) for a in accs)

    @_guard
    def _balance(self, s, r, slots):
        L = s.lang
        accs = self._read(s, "get_accounts").data
        chosen = self._pick_accounts(accs, r.entities)
        if chosen is None:
            wrong = r.entities.get("account_last4")
            s.pending = {"kind": "slot", "slot": "account", "intent": "balance",
                         "ask": lambda L: R.say("which_account", L, n=len(accs), list=self._acc_list(accs, L))}
            self._emit(s, "dialog", "Clarify: which account?", "info", {"accounts": len(accs)})
            return (R.say("no_such_account", L, last4=R.last4_spoken(wrong)) if wrong else "") + s.pending["ask"](L)
        s.done.append("Shared account balance")
        return " ".join(R.say("balance_one", L, type=a["type"], last4=R.last4_spoken(a["last4"]), amount=R.inr(a["balance"]))
                        for a in chosen) + R.say("anything_else", L)

    @_guard
    def _fd(self, s, r, slots):
        L = s.lang
        fd = self._read(s, "get_fd").data
        if not fd:
            return R.say("no_fd", L) + R.say("anything_else", L)
        if r.sub == "amount":
            if fd["maturity_date"] < date.today().isoformat():
                s.done.append("Shared FD details")
                return self._fd_text(fd, L) + R.say("anything_else", L)
            days = max(0, (date.fromisoformat(fd["maturity_date"]) - date.today()).days)
            est = fd["balance"] * (1 + fd["rate"] / 400) ** (days / 91.25)
            s.done.append("Shared estimated FD maturity amount")
            return R.say("fd_amount", L, date=R.spoken_date(fd["maturity_date"], L), amount=R.inr(round(est)), rate=fd["rate"]) + R.say("anything_else", L)
        s.done.append("Shared FD details")
        return self._fd_text(fd, L) + R.say("anything_else", L)

    @_guard
    def _loan(self, s, r, slots):
        L = s.lang
        loan = self._read(s, "get_loan").data
        if not loan:
            return R.say("no_loan", L) + R.say("anything_else", L)
        s.done.append("Shared EMI amount and due date")
        return self._loan_text(loan, L) + R.say("anything_else", L)

    @_guard
    def _cc(self, s, r, slots):
        L = s.lang
        cc = self._read(s, "get_credit_card").data
        if not cc:
            return R.say("no_cc", L) + R.say("anything_else", L)
        s.done.append("Shared credit card dues")
        return self._cc_text(cc, L) + R.say("anything_else", L)

    @_guard
    def _txn(self, s, r, slots):
        L = s.lang
        accs = self._read(s, "get_accounts").data
        if r.sub == "find":
            return self._find_txn(s, accs, r.entities["find"])
        chosen = self._pick_accounts(accs, r.entities)
        if chosen is None:
            s.pending = {"kind": "slot", "slot": "account", "intent": "txn_history", "count": r.entities.get("count"),
                         "ask": lambda L: R.say("which_account_txn", L, list=self._acc_list(accs, L))}
            self._emit(s, "dialog", "Clarify: which account?", "info", {"accounts": len(accs)})
            return s.pending["ask"](L)
        n = min(5, r.entities.get("count") or slots.get("count") or 5)
        parts = []
        for acc in chosen[:2]:
            txns = self._read(s, "get_transactions", account_last4=acc["last4"], n=n).data
            if not txns:
                parts.append(R.say("no_txn", L))
                continue
            kinds = R.T["txn_kind"].get(L, R.T["txn_kind"]["en"])
            items = "; ".join(R.say("txn_item", L, date=R.spoken_date(t["date"], L), desc=t["description"], kind=kinds[t["type"]],
                                    amount=R.inr(t["amount"])) for t in txns)
            parts.append(R.say("txn_intro", L, n=len(txns), last4=R.last4_spoken(acc["last4"])) + items + ("।" if L in ("hi", "raj") else "."))
        s.done.append("Read out recent transactions")
        return " ".join(parts) + R.say("anything_else", L)

    def _find_txn(self, s, accs, wanted):
        """"Was my salary credited?", "that 799 debit": look through every account and say what is there, or that it isn't."""
        L, kinds = s.lang, R.T["txn_kind"].get(s.lang, R.T["txn_kind"]["en"])
        txns = sorted((t for a in accs for t in self._read(s, "get_transactions", account_last4=a["last4"], n=10).data), key=lambda t: t["date"] or "", reverse=True)
        line = lambda t: R.say("txn_item", L, date=R.spoken_date(t["date"], L), desc=t["description"], kind=kinds[t["type"]], amount=R.inr(t["amount"]))  # noqa: E731
        hits = details.find(txns, wanted)
        s.done.append("Looked for a transaction")
        if hits:
            return R.say("txn_found", L, n=len(hits)) + "; ".join(map(line, hits)) + ("।" if L in ("hi", "raj") else ".") + R.say("txn_unclear", L)
        if not txns:
            return R.say("no_txn", L) + R.say("anything_else", L)
        s.offer_dept = "deposits"
        return R.say("txn_none", L, latest=line(txns[0])) + R.say("anything_else" if wanted.get("type") == "CR" else "txn_unclear", L)

    @_guard
    def _summary(self, s, r, slots):
        L = s.lang
        d = self._read(s, "get_summary").data
        s.done.append("Shared relationship summary")
        return self._summary_text(d, L) + R.say("anything_else", L)

    @_guard
    def _block(self, s, r, slots):
        L = s.lang
        slots = dict(slots)
        for k in ("card_kind", "block_type"):
            if r.entities.get(k):
                slots[k] = r.entities[k]
        dc = self._read(s, "get_debit_card").data
        cc = self._read(s, "get_credit_card").data
        kind = slots.get("card_kind")
        if not kind and r.entities.get("account_last4") and r.entities["account_last4"] in (dc["last4"], (cc or {}).get("last4")):
            kind = slots["card_kind"] = "debit" if r.entities["account_last4"] == dc["last4"] else "credit"
        if not kind:
            if not cc:
                kind = slots["card_kind"] = "debit"
            else:
                s.pending = {"kind": "slot", "slot": "card_kind", "intent": "card_block", "slots": slots,
                             "ask": lambda L: R.say("which_card", L, d=R.last4_spoken(dc["last4"]), c=R.last4_spoken(cc["last4"]))}
                self._emit(s, "dialog", "Clarify: which card?", "info", {})
                return s.pending["ask"](L)
        named = r.entities.get("account_last4")
        if named and named not in (dc["last4"], (cc or {}).get("last4")):
            slots.pop("card_kind", None)
            s.pending = {"kind": "slot", "slot": "card_kind", "intent": "card_block", "slots": slots,
                         "ask": lambda L: R.say("which_card", L, d=R.last4_spoken(dc["last4"]), c=R.last4_spoken(cc["last4"])) if cc else R.say("only_debit", L, last4=R.last4_spoken(dc["last4"]))}
            return R.say("no_such_card", L, last4=R.last4_spoken(named)) + s.pending["ask"](L)
        card = dc if kind == "debit" else cc
        if not card:
            return R.say("no_cc", L) + R.say("anything_else", L)
        if str(card.get("status", "")).startswith("Blocked"):
            return R.say("already_blocked", L) + R.say("anything_else", L)
        if not slots.get("block_type"):
            s.pending = {"kind": "slot", "slot": "block_type", "intent": "card_block", "slots": slots, "ask": lambda L: R.say("block_type", L)}
            self._emit(s, "dialog", "Clarify: temporary or permanent?", "info", {})
            return s.pending["ask"](L)
        token = self.control.propose(s, "block_card", {"kind": kind, "block_type": slots["block_type"]})
        s.pending = {"kind": "confirm", "token": token, "action": "block_card", "slots": slots, "last4": card["last4"],
                     "ask": lambda L: R.say("block_confirm", L, how=R.word("block_how", L, slots["block_type"]), kind=R.word("kind", L, kind),
                                            last4=R.last4_spoken(card["last4"]))}
        return s.pending["ask"](L)

    def _changes_text(self, changes, L):
        return ", ".join(f"{R.word('channel_name', L, ch)} {R.word('state_word', L, v)}" for ch, v in changes.items())

    @_guard
    def _controls(self, s, r, slots):
        L = s.lang
        changes = dict(slots.get("channels") or {})
        changes.update({k: v for k, v in (r.entities.get("channels") or {}).items()})
        dc = self._read(s, "get_debit_card").data
        if str(dc.get("status", "")).startswith("Blocked"):
            return R.say("card_blocked_no_controls", L) + R.say("anything_else", L)
        if not changes:
            s.pending = {"kind": "slot", "slot": "channels", "intent": "card_controls", "slots": {}, "ask": lambda L: R.say("ask_channel", L)}
            self._emit(s, "dialog", "Clarify: which usage?", "info", {})
            return s.pending["ask"](L)
        if any(v is None for v in changes.values()):
            unclear = [ch for ch, v in changes.items() if v is None]
            s.pending = {"kind": "slot", "slot": "onoff", "intent": "card_controls", "slots": {"channels": changes},
                         "ask": lambda L: R.say("ask_onoff", L, channels=", ".join(R.word("channel_name", L, ch) for ch in unclear))}
            self._emit(s, "dialog", "Clarify: on or off?", "info", {})
            return s.pending["ask"](L)
        needed = {ch: v for ch, v in changes.items() if dc.get(ch) != v}
        if not needed:
            return R.say("controls_noop", L, changes=self._changes_text(changes, L)) + R.say("anything_else", L)
        token = self.control.propose(s, "set_card_channels", {"changes": needed})
        s.pending = {"kind": "confirm", "token": token, "action": "set_card_channels", "slots": {"channels": needed}, "last4": dc["last4"],
                     "ask": lambda L: R.say("controls_confirm", L, last4=R.last4_spoken(dc["last4"]), changes=self._changes_text(needed, L))}
        return s.pending["ask"](L)

    # ------------------------------------------------------------ clarification & confirmation
    def _on_slot(self, s, r):
        p, ents, L = s.pending, r.entities, s.lang
        filled = {
            "account": any(k in ents for k in ("all", "account_last4", "account_type", "ordinal")),
            "card_kind": "card_kind" in ents,
            "block_type": "block_type" in ents,
            "channels": "channels" in ents,
            "onoff": bool(nlu.OFF.search(r.norm) or nlu.ON.search(r.norm)),
        }[p["slot"]]
        if filled:
            s.pending = None
            slots = dict(p.get("slots") or {})
            if p["slot"] == "onoff":
                val = "Disabled" if nlu.OFF.search(r.norm) else "Enabled"
                slots["channels"] = {ch: (v or val) for ch, v in slots["channels"].items()}
            if p.get("count"):
                slots["count"] = p["count"]
            self._emit(s, "dialog", f"Slot filled: {p['slot']}", "ok", {})
            return self._personal(s, p["intent"], r, slots)
        if r.deny and r.intent in ("deny", "unknown"):
            s.pending = None
            return R.say("cancelled", L) + R.say("anything_else", L)
        if r.intent not in ("unknown", "affirm", "deny", p["intent"]) and r.confidence >= 0.7:
            s.pending = None  # the caller changed the subject
            return None
        s.low_conf += 1
        if s.low_conf >= LOW_CONFIDENCE_LIMIT + 1:
            return self._escalate(s, "low_confidence", TOPIC_DEPT.get(p["intent"], "care"))
        return p["ask"](L)

    def _on_confirm(self, s, r):
        p, L = s.pending, s.lang
        if r.intent == "detail":  # "wait, which card are you going to block?": stop, then answer
            self.control.cancel(s, p["token"])
            s.pending = None
            return self._route(s, r)
        changed = any(k in r.entities for k in ("block_type", "card_kind", "channels"))
        if r.affirm and not r.deny and not changed:
            s.pending = None
            if not self.control.confirm(s, p["token"]):
                return R.say("action_failed", L) + R.say("anything_else", L)
            res = self.control.execute(s, p["token"])
            if not res.allowed:
                if res.reason == "service_unavailable":
                    return R.say("service_down", L) + self._escalate(s, "service_unavailable", "cards")
                return R.say("action_failed", L) + " " + self._escalate(s, "action_failed", "cards")
            ref = res.data["reference"]
            if p["action"] == "block_card":
                bt = p["slots"]["block_type"]
                s.done.append(f"Blocked {p['slots']['card_kind']} card ••{p['last4']} ({bt}), ref {ref}")
                s.offer_dept = "cards" if bt == "permanent" else None
                s.again = lambda L: R.say("block_done", L, kind=R.word("kind", L, p["slots"]["card_kind"]), last4=R.last4_spoken(p["last4"]),
                                          how=R.word("block_how", L, bt), ref=ref) + R.say("block_replace" if bt == "permanent" else "anything_else", L)
                return s.again(L)
            s.done.append(f"Changed card usage: {self._changes_text(p['slots']['channels'], 'en')}, ref {ref}")
            s.again = lambda L: R.say("controls_done", L, changes=self._changes_text(p["slots"]["channels"], L), last4=R.last4_spoken(p["last4"]),
                                      ref=ref) + R.say("anything_else", L)
            return s.again(L)
        if changed:  # e.g. "nahi, temporary karo": cancel and re-propose with the correction
            self.control.cancel(s, p["token"])
            s.pending = None
            self._emit(s, "dialog", "Correction during confirmation: re-proposing", "info", {})
            intent = "card_block" if p["action"] == "block_card" else "card_controls"
            slots = dict(p["slots"])
            if intent == "card_controls":
                slots = {}
            return self._personal(s, intent, r, slots)
        if r.deny:
            self.control.cancel(s, p["token"])
            s.pending = None
            return R.say("cancelled", L) + R.say("anything_else", L)
        if r.intent in ("human_agent", "dispute"):
            self.control.cancel(s, p["token"])
            s.pending = None
            return self._route(s, r)
        return R.say("confirm_reask", L)

    # ------------------------------------------------------------ knowledge base
    def _kb(self, s, r):
        L = s.lang
        s.again = lambda L: self._redo(s, lambda: self._kb(s, r))
        if r.sub == "rate":
            rows = self.kb.find_rates(r.norm)
            if rows:
                s.citation = {"file": self.kb.rates_file, "section": ", ".join(f"{x['product']} / {x['variant']}" for x in rows),
                              "mode": "rate sheet row", "provenance": rows[0].get("source")}
                self._emit(s, "kb", f"Rate sheet lookup: {len(rows)} row(s)", "ok", s.citation)
                text = " ".join(R.say("rate", L, product=x["product"], variant=x["variant"], rate=x["rate_pct_pa"]) for x in rows)
                if any("ILLUSTRATIVE" in (x.get("source") or "") for x in rows):
                    text += R.say("rate_illustrative", L)
                elif any("23 April 2026" in (x.get("source") or "") for x in rows):
                    text += R.say("rate_dated", L)
                s.done.append("Shared rate from rate sheet")
                return text + R.say("anything_else", L)
        hits = self.kb.search(r.norm)
        self._emit(s, "kb", "Knowledge-base search", "info",
                   {"top": [f"{sc} · {c.source} › {c.heading}" for sc, c in hits]})
        if not hits or hits[0][0] < KB_MIN_SCORE:
            self._emit(s, "kb", "No grounded answer: refusing to guess", "warn", {})
            s.offer_dept = "care"
            s.again = lambda L: R.say("kb_none", L)
            return R.say("kb_none", L)
        score, chunk = hits[0]
        answer, mode = chunk.spoken.get(L) or (chunk.spoken.get("hi") if L == "raj" else None), "spoken line written in the KB"
        if not answer and llm.available():
            answer, mode = llm.ground(r.text, chunk.text, L), "LLM rephrasing of this passage only"
        if not answer:
            sentences = re.split(r"(?<=[.!?।])\s+", chunk.text.strip())
            answer, mode = " ".join(sentences[:2]), "first sentences of the passage"
        s.citation = {"file": chunk.source, "section": chunk.heading, "mode": mode, "bm25": score,
                      "runner_up": hits[1][0] if len(hits) > 1 else None, "excerpt": chunk.text[:180]}
        self._emit(s, "kb", f"Answer grounded in {chunk.source} › {chunk.heading}", "ok", s.citation)
        s.done.append(f"Answered: {chunk.heading}")
        if OFFER.search(answer):
            head = chunk.heading.lower()
            s.offer_dept = "cards" if "card" in head else "loans" if "loan" in head else "care"
            return answer
        return answer + R.say("anything_else", L)

    # ------------------------------------------------------------ endings
    def _escalate(self, s, reason, dept="care"):
        L = s.lang
        if s.pending and s.pending.get("kind") == "confirm":
            self.control.cancel(s, s.pending["token"])
        s.pending = None
        who = (f"{s.name} (verified)" if s.auth == "verified" else
               "Caller ID matched a customer, not verified" if s.claimed_cif else "Unverified caller")
        needs = [i for i in s.intents if i in INTENT_DESC]  # what the call was about says more than "asked for a person"
        need = INTENT_DESC[next((i for i in reversed(needs) if i != "human_agent"), needs[-1])] if needs else "General enquiry"
        summary = {"who": who, "need": need, "done": s.done or ["Nothing completed yet"],
                   "why_transferred": REASON_DESC.get(reason, reason), "language": s.lang}
        s.transfer = {"dept": dept, "reason": reason, "summary": summary}
        s.ended, s.outcome = True, "transferred"
        self._emit(s, "escalation", f"Warm transfer → {R.word('dept', 'en', dept)} team", "warn", summary)
        prefix = R.say("transfer_sorry", L) if reason in ("frustration", "auth_failed", "action_failed") else ""
        return prefix + R.say("transfer", L, dept=R.word("dept", L, dept))

    def _end(self, s):
        s.ended = True
        s.outcome = "resolved" if s.done else "ended"
        self._emit(s, "system", "Call closed by Vaani", "ok", {"outcome": s.outcome})
        return R.say("goodbye", s.lang)


class _ServiceDown(Exception):
    pass
