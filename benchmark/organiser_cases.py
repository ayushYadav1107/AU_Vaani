"""The organisers' single test questions, on the customer data they provided.

    python -m benchmark.organiser_cases

Each question is asked on its own call by a verified caller. What counts as right was decided by the team after reading every
answer, and the questions were used to improve the rules, so this is a regression check and not a score on unseen questions.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from backend import config  # noqa: E402
from backend.audit import Audit  # noqa: E402
from backend.dialogue import Engine  # noqa: E402
from backend.kb import KnowledgeBase  # noqa: E402
from backend.mock_bank import MockBank  # noqa: E402

CASES = Path(__file__).with_name("organiser_cases.json")
TOPICS = {"1": "Savings account", "2": "Fixed deposit", "3": "Loan", "4": "Credit card", "5": "Debit card controls", "6": "Transactions", "7": "Summary", "8": "Products"}


def ask(bank, kb, said):
    """What she understood, and the team if the call was handed over: "detail/fd_renew", "dispute>disputes"."""
    caller, engine = bank.demo_callers()[0], Engine(bank, Audit(":memory:"), kb)
    cid = engine.start_call(caller["mobile"])["call_id"]
    engine.handle_text(cid, "balance")
    engine.handle_dtmf(cid, caller["cif_last4"])
    engine.sessions[cid].pending = engine.sessions[cid].last_topic = None
    turn = engine.handle_text(cid, said)
    heard = next((e["label"].split(" ·")[0].replace(" / ", "/") for e in turn["events"] if e["kind"] == "nlu"), "-")
    return heard + (">" + turn["transfer"]["dept"] if turn["transfer"] else ""), turn


def main():
    config.LLM_PROVIDER = ""  # rules only
    bank, kb = MockBank(latency=False), KnowledgeBase()
    if not bank.source.startswith("Excel"):
        sys.exit("The provided Excel file is not in data/.")
    by, wrong = defaultdict(lambda: [0, 0]), 0
    for c in json.loads(CASES.read_text(encoding="utf-8")):
        got, turn = ask(bank, kb, c["said"])
        ok = got == c["expect"] and c.get("file", "") in ((turn["citation"] or {}).get("section") or "")
        by[c["topic"]][0] += ok
        by[c["topic"]][1] += 1
        wrong += not ok
        if not ok:
            print(f"FAIL {c['said']}\n     expected {c['expect']}, got {got}")
        bank.reset()
    for k, (a, n) in by.items():
        print(f"| {TOPICS[k]} | {n} | {a} |")
    print(f"| **All** | **{sum(n for _, n in by.values())}** | **{sum(a for a, _ in by.values())}** |")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
