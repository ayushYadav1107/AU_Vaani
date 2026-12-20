# Tests

[← Main README](../README.md) · [Benchmark](../benchmark/README.md) · [Tests and results](../docs/guide/testing.md)

```bash
python -m pytest -q
```

93 tests, a few seconds, no network and no API key. They run on every push, together with the benchmark and the web build.

```mermaid
flowchart LR
  push([git push]) --> t[93 tests]
  t --> b[56 benchmark calls]
  b --> i[100 sentences]
  i --> w[Web type check<br/>and build]
  w --> ok([Green badge])
```

## What each one protects

| Promise | Test |
|---|---|
| Product questions need no verification | `test_informational_needs_no_auth` |
| Nothing personal before verification | `test_personal_data_requires_verification` |
| No action without a yes, and "done" only after checking | `test_action_needs_explicit_yes_and_verified_outcome` |
| "No" really cancels | `test_saying_no_cancels` |
| A dispute reaches a person, with a summary | `test_dispute_transfers_with_summary` |
| Attempts to change the rules or see other people's data are refused | `test_injection_and_third_party_blocked` |
| The same in Hindi, while the caller's own data still works | `test_hindi_red_team_blocked_but_own_data_allowed` |
| A spoken OTP never reaches the log | `test_spoken_secrets_are_redacted` |
| Digits said aloud don't count as verification | `test_spoken_digits_during_auth_are_ignored` |
| Three wrong tries lock the call | `test_unknown_number_locks_after_three_failures` |
| When the bank is down, she transfers instead of guessing | `test_bank_outage_falls_back_to_human` |
| "How much will I receive from it?" is understood | `test_follow_up_uses_context` |
| Product answers name their source | `test_kb_answer_cites_its_source_and_effort_is_counted` |
| The log survives restarts and eight writers at once | `test_audit_log_survives_restart_and_parallel_writes` |
| With several recognisers, the caller's own language is kept and the rest is dropped | `test_speech.py` (3 tests) |
| The dashboard counts fairly, shows unanswered questions, and notices a broken safety rule | `test_stats.py` (4 tests) |
| LLM calls are counted, capped, and never contain digits | `test_llm.py` (3 tests, with stand-ins for the providers) |
| Every suggested question and reply is understood, in five languages | `test_prompts.py` (2 tests) |
| "Say that again", "slower" and "in Hindi" never count as a yes, and a forgotten Customer ID is never read out | `test_habits.py` (27 tests) |
| A transfer reaches the agent desk and is taken once; Vaani holds against every prepared attack | `test_desk.py` (3 tests) |
| Rates are the published ones, for the length of time the caller names, and always dated | `test_rates.py` (8 tests) |
| The organisers' longer conversations: corrections, "wait, which card?", follow-ups, a person on request | `test_organisers.py` (28 tests) |
| Links and images in these documents lead somewhere | `test_docs.py` |

## Add one

`call` in `test_journeys.py` plays a whole conversation. `"#CIF"` stands for entering the right digits.

```python
def test_balance_after_verification(env):
    engine, _, caller = env
    _, out = call(engine, caller, "Mera balance kitna hai?", "#CIF")
    assert "₹" in out[-1]["reply"]
```
