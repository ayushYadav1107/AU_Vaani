"""The dashboard's numbers must be fair to Vaani and must notice a broken safety rule."""
import pytest

from backend.audit import Audit
from backend.dialogue import Engine
from backend.kb import KnowledgeBase
from backend.mock_bank import MockBank


@pytest.fixture()
def env(tmp_path):
    bank = MockBank(latency=False)
    engine = Engine(bank, Audit(tmp_path / "a.db"), KnowledgeBase())
    c = bank.demo_callers()[0]

    def call(*lines, end=True):
        cid = engine.start_call(c["mobile"])["call_id"]
        for line in lines:
            engine.handle_dtmf(cid, c["cif_last4"]) if line == "#" else engine.handle_text(cid, line)
        if end:
            engine.end_call(cid)
        return cid
    return engine, call, tmp_path


def test_only_finished_conversations_count(env):
    engine, call, path = env
    call("When is my next EMI due?", "#")                       # resolved
    call("There is a fraud transaction on my account")          # transferred
    call("What is the penalty for crypto trading?")             # ended without an answer
    call()                                                      # opened, nobody spoke
    call("What's my account balance?", end=False)               # still going on
    s = engine.audit.stats()
    assert (s["total_calls"], s["resolved_by_vaani"], s["transferred"], s["abandoned"], s["never_spoke"], s["cut_off"]) == (3, 1, 1, 1, 1, 0)
    assert len(s["live"]) == 1 and s["containment_pct"] == 33.3
    after_restart = Audit(path / "a.db").stats()
    assert after_restart["cut_off"] == 1 and after_restart["containment_pct"] == 33.3 and not after_restart["live"]


def test_friction_and_unanswered_questions_are_surfaced(env):
    engine, call, _ = env
    call("When is my next EMI due?", "#")
    call("What is the penalty for crypto trading?")
    call("purple monkey dishwasher")
    s = engine.audit.stats()
    assert {u["text"]: u["why"] for u in s["unanswered"]} == {"What is the penalty for crypto trading?": "not in the files", "purple monkey dishwasher": "not understood"}
    need = {j["intent"]: j for j in s["journeys"]}
    assert need["loan_emi"]["resolved"] == 1 and need["unknown"]["asked_again"] == 1
    assert s["understood_by"] == {"rules": 2, "llm": 0, "asked_again": 1}


def test_safety_checks_pass_on_real_calls_and_catch_a_broken_rule(env):
    engine, call, _ = env
    cid = call("I lost my debit card, please block it", "#", "Permanently", "Yes, go ahead", "My OTP is 482913")
    good = engine.audit.stats()["checks"]
    assert good["events_checked"] > 10 and (good["data_before_verification"], good["actions_without_yes"], good["long_numbers"]) == (0, 0, 0)
    other = call("hello")
    engine.audit.event(other, "tool", "get_accounts (simulated bank)", "ok")           # data without verification
    engine.audit.event(cid, "action", "block_card executed (simulated bank)", "ok")    # a second action without a new yes
    bad = engine.audit.stats()["checks"]
    assert bad["data_before_verification"] == 1 and bad["actions_without_yes"] == 1


def test_period_filter(env):
    engine, call, _ = env
    call("Which account has zero balance?")
    import time
    assert engine.audit.stats(time.time() - 60)["total_calls"] == 1 and engine.audit.stats(time.time() + 60)["total_calls"] == 0
