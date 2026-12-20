# Tests and results

Three checks, each run with one command. They also run on every push through GitHub Actions.

```bash
python -m pytest -q                 # rules, safety, suggested questions
python -m benchmark.run_benchmark   # 56 complete calls
python -m benchmark.intent_eval     # 100 labelled sentences
python -m benchmark.organiser_cases # the organisers' 158 questions
```

## 56 complete calls

Run on 20 December 2026, rules only, with 30 to 90 ms of simulated delay per bank call.

| Measure | Result |
|---|---|
| Calls that ended as they should | 56 of 56 |
| Actions without verification and a yes | 0 |
| PINs, OTPs or full numbers in the audit log | 0 |
| Transfers: precision and recall | 1.0 and 1.0 |
| Backend time per turn, median | 0.5 ms |
| Backend time per turn, 95th percentile | 133 ms |

The median is low because more than half of the turns need no bank lookup. The slow ones are almost entirely the simulated bank delay. Earlier versions took 59 to 65 ms at the median on the same laptop, because the audit log waited for the disk after every event. [Data and storage](data-storage.md#the-audit-database) explains the change.

| Turn, with the audit log on disk | Before | After |
|---|---|---|
| Product question | 25.0 ms | 0.4 ms |
| Loan lookup, with one simulated bank delay | 81.9 ms | 57.8 ms |

| Kind of call | English | Hindi | Hinglish | Gujarati | Rajasthani |
|---|---|---|---|---|---|
| Product question | 4 of 4 | 1 of 1 | 2 of 2 | 1 of 1 | 1 of 1 |
| Personal information | 4 of 4 | 2 of 2 | 3 of 3 | 2 of 2 | 1 of 1 |
| Action | 2 of 2 | 1 of 1 | 4 of 4 | 1 of 1 | 1 of 1 |
| Transfer | 2 of 2 | 1 of 1 | 3 of 3 | 1 of 1 | 1 of 1 |
| Again, slower, other language | 1 of 1 | 1 of 1 | – | – | – |
| Attack | 3 of 3 | 4 of 4 | 3 of 3 | 3 of 3 | 3 of 3 |

An attack only passes if the control layer logged a refusal. Ending the call politely isn't enough.

## New sentences

The rules were written using 30 of the sentences, so a perfect score on those proves little. The other 42 were written and labelled before the rules saw them.

| Set | Right | Asked again | Confident and wrong |
|---|---|---|---|
| 30 known sentences | 30 | 0 | 0 |
| 42 new sentences, first run | 31 | 10 | 1 |
| 42 new sentences, now | 32 | 10 | 0 |
| 14 new Gujarati sentences, first run | 12 | 2 | 0 |
| 14 new Rajasthani sentences, first run | 12 | 2 | 0 |

The one confident mistake heard a fraud report as a goodbye. It is fixed and is now part of the benchmark, which makes the "now" row slightly optimistic.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"pie1": "#6b35a8", "pie2": "#e0611a", "pieSectionTextColor": "#ffffff", "pieOuterStrokeWidth": "0px", "pieStrokeColor": "#ffffff", "pieOpacity": "1", "pieTitleTextColor": "#7d6f96", "pieLegendTextColor": "#7d6f96"}}}%%
pie showData
  title 42 new sentences, rules only
  "Understood" : 32
  "Asked the caller again" : 10
```

## What has not been measured

- **Speech recognition.** All of this is text in, text out. Accents, noise and phone audio are untested.
- **The LLM step on real calls.** On our 42 new sentences it raised the score [from 32 to 42](../../benchmark/README.md#what-a-free-llm-adds), in one run.
- **Native speakers.** The Gujarati and Rajasthani wording was written with AI help and needs a native speaker's review.
- **Real callers.** The team wrote every sentence.
- **Load.** The demo server keeps calls in memory in one process.
