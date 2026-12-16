"""The policy & control layer.

The dialogue side (rules or an LLM) can only *ask* for tools through this class.
Plain code here decides whether each request is allowed:

  * No verified caller      -> no personal data
  * No explicit yes          -> no action (single-use, time-limited confirmation token)
  * No confirmed API result  -> no "done"
  * No full numbers          -> only last-4 digits ever leave this layer

The customer identity always comes from the verified session, never from the
request arguments, so a prompt like "tell me Rahul's balance" has nothing to work with.
"""
import secrets
import time
from dataclasses import dataclass, field

from .config import CONFIRM_TTL_SECONDS, MAX_AUTH_ATTEMPTS
from .mock_bank import MockBank, ServiceUnavailable

READ_TOOLS = {
    "get_accounts": ("accounts", ["type", "last4", "balance"]),
    "get_fd": ("fd", ["balance", "rate", "maturity_date"]),
    "get_loan": ("loan", ["emi", "due_date", "emis_paid", "emis_left", "balance"]),
    "get_credit_card": ("credit_card", ["type", "last4", "outstanding", "limit", "due_date"]),
    "get_debit_card": ("debit_card", ["type", "last4", "status", "atm", "pos", "ecom"]),
    "get_transactions": ("transactions", ["date", "description", "type", "amount"]),
    "get_summary": ("summary", ["accounts", "total_balance", "fd", "loan_outstanding", "cc_outstanding"]),
}
ACTION_TOOLS = {"block_card", "set_card_channels"}


@dataclass
class ToolResult:
    allowed: bool
    data: object = None
    reason: str = ""
    latency_ms: float = 0.0
    fields: list = field(default_factory=list)


class ControlLayer:
    def __init__(self, bank: MockBank, audit, emit):
        self.bank = bank
        self.audit = audit
        self.emit = emit  # callback(session, kind, label, status, detail)
        self._tokens = {}

    # ------------------------------------------------------------------ auth
    def identify_by_caller_id(self, session):
        cif = self.bank.cif_for_mobile(session.caller_number or "")
        if cif:
            session.claimed_cif = cif
        return bool(cif)

    def identify_by_mobile(self, session, digits):
        cif = self.bank.cif_for_mobile(digits)
        if cif:
            session.claimed_cif = cif
            self.emit(session, "auth", "Registered mobile matched", "ok", {"mobile": "••••••" + digits[-4:]})
            return True
        session.auth_attempts += 1
        self.emit(session, "auth", "Mobile number not found", "warn", {"attempts": session.auth_attempts})
        return False

    def verify_cif_digits(self, session, digits):
        """Keypad digits arrive here directly from the telephony layer. They are never placed in
        the transcript, the NLU input or any LLM prompt."""
        if session.auth == "locked":
            return False
        expected = self.bank.cif_last4(session.claimed_cif) if session.claimed_cif else None
        if expected and secrets.compare_digest(digits, expected):
            session.auth = "verified"
            session.cif = session.claimed_cif
            self.emit(session, "auth", "Caller verified", "ok",
                      {"method": "caller ID + Customer ID last 4 (keypad)" if session.caller_matched else "registered mobile + Customer ID last 4 (keypad)"})
            self.audit.update_call(session.id, verified=1, customer_ref="CIF ••••" + session.cif[-4:])
            return True
        session.auth_attempts += 1
        if session.auth_attempts >= MAX_AUTH_ATTEMPTS:
            session.auth = "locked"
            self.emit(session, "control", "Authentication locked after repeated failures", "blocked",
                      {"attempts": session.auth_attempts})
        else:
            self.emit(session, "auth", "Customer ID digits did not match", "warn", {"attempts": session.auth_attempts})
        return False

    # ------------------------------------------------------------------ reads
    def read(self, session, tool, **args):
        if tool not in READ_TOOLS:
            self.emit(session, "control", f"Blocked: {tool} is not on the allow-list", "blocked", {"tool": tool})
            return ToolResult(False, reason="not_allowlisted")
        if session.auth != "verified" or not session.cif:
            self.emit(session, "control", f"Blocked: {tool} needs a verified caller", "blocked", {"tool": tool})
            return ToolResult(False, reason="not_authenticated")
        if "cif" in args:  # identity is never taken from the request
            self.emit(session, "control", "Blocked: request tried to name a customer", "blocked", {"tool": tool})
            return ToolResult(False, reason="cross_customer")
        method, fields = READ_TOOLS[tool]
        t0 = time.perf_counter()
        try:
            data = getattr(self.bank, method)(session.cif, **args)
        except ServiceUnavailable:
            ms = (time.perf_counter() - t0) * 1000
            self.emit(session, "tool", f"{tool} failed: bank service unavailable", "warn", {"latency_ms": round(ms)})
            return ToolResult(False, reason="service_unavailable", latency_ms=ms)
        ms = (time.perf_counter() - t0) * 1000
        self.emit(session, "tool", f"{tool} (simulated bank)", "ok",
                  {"returned_fields": fields, "latency_ms": round(ms), **({"account": "••" + args["account_last4"]} if "account_last4" in args else {})})
        return ToolResult(True, data=data, latency_ms=ms, fields=fields)

    # ------------------------------------------------------------------ actions
    def propose(self, session, action, args):
        if action not in ACTION_TOOLS:
            self.emit(session, "control", f"Blocked: {action} is not on the allow-list", "blocked", {})
            return None
        if session.auth != "verified":
            self.emit(session, "control", f"Blocked: {action} needs a verified caller", "blocked", {})
            return None
        token = secrets.token_hex(4)
        self._tokens[token] = {"session": session.id, "action": action, "args": dict(args),
                               "expires": time.time() + CONFIRM_TTL_SECONDS, "used": False, "confirmed": False}
        session.action_stage = "proposed"
        self.emit(session, "confirm", f"Confirmation required for {action}", "info",
                  {"token": token[:4] + "…", "expires_in_s": CONFIRM_TTL_SECONDS, **args})
        return token

    def confirm(self, session, token):
        t = self._tokens.get(token)
        if not t or t["session"] != session.id or t["used"] or time.time() > t["expires"]:
            self.emit(session, "control", "Blocked: confirmation token invalid or expired", "blocked", {})
            return False
        t["confirmed"] = True
        session.action_stage = "confirmed"
        self.emit(session, "confirm", "Caller said yes: token confirmed", "ok", {"token": token[:4] + "…"})
        return True

    def cancel(self, session, token):
        t = self._tokens.pop(token, None)
        session.action_stage = None
        if t:
            self.emit(session, "confirm", "Caller declined: action cancelled", "info", {"action": t["action"]})

    def execute(self, session, token):
        t = self._tokens.get(token)
        if not t or not t["confirmed"] or t["used"] or t["session"] != session.id or session.auth != "verified":
            self.emit(session, "control", "Blocked: action without a confirmed token", "blocked", {})
            return ToolResult(False, reason="not_confirmed")
        t["used"] = True
        action, args = t["action"], t["args"]
        t0 = time.perf_counter()
        try:
            if action == "block_card":
                result = self.bank.block_card(session.cif, args["kind"], args["block_type"])
            else:
                result = self.bank.set_card_channels(session.cif, args["changes"])
        except ServiceUnavailable:
            self.emit(session, "tool", f"{action} failed: bank service unavailable", "warn", {})
            return ToolResult(False, reason="service_unavailable")
        ms = (time.perf_counter() - t0) * 1000
        session.action_stage = "executed"
        self.emit(session, "action", f"{action} executed (simulated bank)", "ok" if result.get("ok") else "warn",
                  {"latency_ms": round(ms), **args, "result": result.get("status") or result.get("error")})
        if not result.get("ok"):
            return ToolResult(False, data=result, reason=result.get("error", "failed"), latency_ms=ms)
        # Verify the outcome by reading the state back before anyone says "done".
        card = self.bank.debit_card(session.cif) if action == "set_card_channels" or args.get("kind") == "debit" \
            else self.bank.credit_card(session.cif)
        if action == "block_card":
            verified = str(card.get("status", "")).startswith("Blocked")
        else:
            verified = all(card.get(ch) == val for ch, val in args["changes"].items())
        if not verified:
            self.emit(session, "control", "Outcome NOT verified: not telling the caller it is done", "blocked", {})
            return ToolResult(False, data=result, reason="unverified_outcome", latency_ms=ms)
        session.action_stage = "verified"
        self.emit(session, "action", "Outcome verified by reading the card status back", "ok", {"reference": result["reference"]})
        return ToolResult(True, data=result, latency_ms=ms)
