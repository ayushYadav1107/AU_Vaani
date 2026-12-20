"""The rate sheet: the bank's own published figures, and the right row for the time the caller names."""
import pytest

from backend import nlu
from backend.kb import KnowledgeBase

from .test_journeys import call, env, kinds  # noqa: F401  (env is a fixture)


@pytest.mark.parametrize("said, normal, senior", [
    ("What is the FD interest rate for 1 year?", "6.35", "6.85"), ("FD rate for 13 months", "7.10", "7.60"), ("do saal ki FD ka byaj", "7.00", "7.50"), ("तीन साल की एफडी पर ब्याज", "7.25", "7.75"),
    ("3 મહિનાની એફડી પર વ્યાજ", "4.75", "5.25"), ("FD interest rate for 5 years", "6.75", "7.25"), ("FD ka interest rate kya hai", "7.25", "7.75")])
def test_the_row_for_this_length_of_time(said, normal, senior):
    assert [r["rate_pct_pa"] for r in KnowledgeBase().find_rates(nlu.normalise(said))] == [normal, senior]


def test_senior_citizens_hear_only_their_rate_and_every_rate_is_dated(env):  # noqa: F811
    engine, _, caller = env
    _, out = call(engine, caller, "Senior citizen FD interest rate for 2 years")
    assert "7.50%" in out[-1]["reply"] and "7.00%" not in out[-1]["reply"] and "23 April 2026" in out[-1]["reply"]
    assert "23 April 2026" in out[-1]["citation"]["provenance"]
