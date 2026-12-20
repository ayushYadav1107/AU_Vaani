"""The agent's side of a transfer: who is waiting, what Vaani already did, and what to do next.

Everything comes from the audit trail, so there is nothing to keep in step with the calls. An agent taking or closing a
transfer is an event in that same trail. The steps below are examples written by the team, not AU Bank procedure.
"""
import json

from . import responses as R

BY_REASON = {
    "auth_failed": "The keypad check failed three times. Use the bank's full identity check.",
    "service_unavailable": "The bank system was down during the call. Check that it is back before you look anything up.",
    "action_failed": "The bank didn't confirm the change. Check the card's status first.",
    "frustration": "The caller is upset. Apologise once, then go straight to the request.",
    "low_confidence": "Vaani didn't understand the request. Ask the caller to say it in their own words.",
}
BY_TEAM = {
    "disputes": ["Ask which transaction is wrong, and when it happened.", "If someone else may have the card, offer to block it first.", "Log the dispute and give the caller its reference number."],
    "cards": ["Ask what the caller needs for the card.", "Repeat any change back and wait for a yes."],
    "loans": ["Open the loan and confirm which EMI the caller means."],
    "deposits": ["Open the accounts and confirm which one the caller means."],
    "care": ["Ask one question to find the right team, then stay on the line until they answer."],
}


def advice(call):
    """Next steps and an opening line for one transferred call (a row of the calls table)."""
    summary = json.loads(call["summary"] or "{}")
    verified, team = bool(call["verified"]), call["department"] or "care"
    steps = ["Already verified on the keypad. Don't ask for the Customer ID again." if verified else "Not verified. Don't share any account details yet."]
    if call["escalation_reason"] in BY_REASON:
        steps.append(BY_REASON[call["escalation_reason"]])
    blocked = next((d for d in summary.get("done", []) if d.startswith("Blocked")), None)
    if team == "cards" and blocked:
        steps += ["The card is already blocked. Don't block it again.", "Confirm the delivery address and order the new card."]
    else:
        steps += BY_TEAM.get(team, BY_TEAM["care"])
    lang = summary.get("language", "en")
    name = summary.get("who", "").split(" (")[0] if verified else ""
    opening = R.say("desk_open", lang, name=name, dept=R.word("dept", lang, team)).replace(" ,", ",")
    return {"steps": steps, "opening": opening + ("" if verified else R.say("desk_verify", lang)), "language": lang}


def queue(audit, limit=40):
    """Transferred calls, newest first, each with the agent's status: waiting, taken or closed."""
    rows, marks = audit.transfers(limit)
    out = []
    for c in rows:
        taken, closed = marks.get((c["call_id"], "Agent took the call")), marks.get((c["call_id"], "Agent closed the call"))
        out.append({"call_id": c["call_id"], "at": c["ended_at"], "caller_masked": c["caller_masked"], "customer_ref": c["customer_ref"], "verified": bool(c["verified"]),
                    "team": c["department"], "team_name": R.word("dept", "en", c["department"]), "reason": c["escalation_reason"], "refused": c["control_blocks"],
                    "summary": json.loads(c["summary"] or "{}"), "status": "closed" if closed else "taken" if taken else "waiting",
                    "waited_s": round(taken - c["ended_at"], 1) if taken else None, "advice": advice(c)})
    return out
