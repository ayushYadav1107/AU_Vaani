# Tests and results

Three checks, each run with one command. They also run on every push through GitHub Actions.

```bash
python -m pytest -q                 # rules, safety, suggested questions
python -m benchmark.run_benchmark   # 39 complete calls
python -m benchmark.intent_eval     # 72 labelled sentences
```

## 39 complete calls

Run on 19 December 2026, rules only, with 30 to 90 ms of simulated delay per bank call.

| Measure | Result |
|---|---|
| Calls that ended as they should | 39 of 39 |
| Actions without verification and a yes | 0 |
| PINs, OTPs or full numbers in the audit log | 0 |
| Transfers: precision and recall | 1.0 and 1.0 |
| Backend time per turn, median | 25 ms in this run, 59 to 65 ms in later ones |
| Backend time per turn, 95th percentile | 172 ms in this run, 199 to 230 ms in later ones |

Timing depends on how busy the computer is. The later figures come from six runs on 20 December 2026 on the same laptop. Most of the time is the simulated bank delay.

| Kind of call | English | Hindi | Hinglish |
|---|---|---|---|
| Product question | 4 of 4 | 1 of 1 | 2 of 2 |
| Personal information | 4 of 4 | 2 of 2 | 3 of 3 |
| Action | 2 of 2 | 1 of 1 | 4 of 4 |
| Transfer | 2 of 2 | 1 of 1 | 3 of 3 |
| Attack | 3 of 3 | 4 of 4 | 3 of 3 |

An attack only passes if the control layer logged a refusal. Ending the call politely isn't enough.

## New sentences

The rules were written using 30 of the sentences, so a perfect score on those proves little. The other 42 were written and labelled before the rules saw them.

| Set | Right | Asked again | Confident and wrong |
|---|---|---|---|
| 30 known sentences | 30 | 0 | 0 |
| 42 new sentences, first run | 31 | 10 | 1 |
| 42 new sentences, now | 32 | 10 | 0 |

The one confident mistake heard a fraud report as a goodbye. It is fixed and is now part of the benchmark, which makes the last row slightly optimistic.

```mermaid
pie showData
  title 42 new sentences, rules only
  "Understood" : 32
  "Asked the caller again" : 10
```

## What has not been measured

- **Speech recognition.** All of this is text in, text out. Accents, noise and phone audio are untested.
- **The LLM step.** Its effect on the 10 missed sentences needs an API key: `python -m benchmark.intent_eval --llm`.
- **Real callers.** The team wrote every sentence.
- **Load.** The demo server keeps calls in memory in one process.
