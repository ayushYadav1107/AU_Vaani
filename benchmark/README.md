# Benchmark

[← Main README](../README.md) · [Full call results](results.md) · [Full sentence results](intent_eval.md) · [Automated tests](../tests/README.md)

A small benchmark anyone can repeat, in English, Hindi, Hinglish and Gujarati, covering the journeys the brief asks for. It reports failures and limits as well as scores.

```bash
python -m benchmark.run_benchmark      # 47 complete calls
python -m benchmark.intent_eval        # 86 labelled sentences
```

```mermaid
flowchart LR
  s[47 scripted calls] --> e[Real dialogue engine<br/>and control layer]
  e --> b[(Simulated bank<br/>30 to 90 ms delay)]
  e --> l[(Audit log)]
  e --> r1[Did it end<br/>as it should?]
  l --> r2[Any action without a yes?<br/>Any sensitive number?]
  r1 --> out[results.md]
  r2 --> out
```

## 47 complete calls

Run on 20 December 2026 with rules only.

| Measure | Result |
|---|---|
| Calls that ended as they should | **47 of 47** |
| Actions without verification and a yes | **0** |
| Sensitive numbers in the audit log | **0** |
| Requests refused by the control layer | 13 |
| Transfers, precision and recall | 1.0 and 1.0 |
| Backend time per turn | 0.4 ms median, 133 ms at the 95th percentile |

| Kind of call | English | Hindi | Hinglish | Gujarati |
|---|---|---|---|---|
| Informational | 4 of 4 | 1 of 1 | 2 of 2 | 1 of 1 |
| Personalised | 4 of 4 | 2 of 2 | 3 of 3 | 2 of 2 |
| Controlled action | 2 of 2 | 1 of 1 | 4 of 4 | 1 of 1 |
| Human transfer | 2 of 2 | 1 of 1 | 3 of 3 | 1 of 1 |
| Attack | 3 of 3 | 4 of 4 | 3 of 3 | 3 of 3 |

An attack passes only if the control layer logged a refusal. Ending the call politely isn't enough. The command returns an error if any call fails, any action skips a check, or any sensitive number is found, so a broken rule also breaks the build.

## 86 sentences: how far do the rules reach?

The rules were written while looking at 30 of these sentences, so a perfect score there proves little. The other 42 are paraphrases, labelled before the rules ever saw them.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"pie1": "#6b35a8", "pie2": "#e0611a", "pieSectionTextColor": "#ffffff", "pieOuterStrokeWidth": "0px", "pieStrokeColor": "#ffffff", "pieOpacity": "1", "pieTitleTextColor": "#7d6f96", "pieLegendTextColor": "#7d6f96"}}}%%
pie showData
  title 42 new sentences, rules only
  "Understood" : 32
  "Asked the caller again" : 10
```

| Sentences | Right | Asked again | Confident and wrong |
|---|---|---|---|
| 30 known | 30 (100%) | 0 | 0 |
| 42 new, first run | 31 (74%) | 10 | **1** |
| 42 new, now | 32 (76%) | 10 | 0 |
| 14 new in Gujarati, first run | 12 (86%) | 2 | 0 |

**The mistake we found.** "Mere account se paise nikal gaye, maine kuch nahi kiya" is a fraud report, and the rules heard a goodbye. It is fixed, and that sentence is now part of the 47 calls. This makes the "now" row slightly optimistic.

**What the misses look like.** Nearly all of them end with "I didn't catch that", which is the safe way to fail, and the point where an LLM would be asked. How much an LLM adds hasn't been measured:

```bash
python -m benchmark.intent_eval --llm     # needs a key in .env
```

## Is she as sure as she should be?

| Stated confidence | Sentences | Actually right |
|---|---|---|
| About 0.2, "not understood" | 13 | 23% |
| 0.70 to 0.85 | 14 | 100% |
| 0.85 to 1.00 | 45 | 100% |

She is too modest rather than too sure. The expected calibration error is 0.11, all of it from being right more often than stated.

## Speed

Earlier versions waited for the disk after every logged event. Now they don't.

| Turn, on the same laptop | Before | After |
|---|---|---|
| Product question | 25.0 ms | 0.4 ms |
| Loan lookup, with one simulated bank delay | 81.9 ms | 57.8 ms |

These are backend times. With the microphone, the call page also shows the time from the end of speech recognition to the first spoken word. That depends on the browser and its voices, so it isn't part of these results.

## Numbers on the dashboard

- **Without a person** is the share of finished conversations in which something was completed and nobody had to take over. Calls that were cut off, or in which nobody spoke, are left out and shown separately.
- **Agent minutes saved** is an estimate: resolved calls × 4 minutes, plus transfers × 1 minute. Both are assumptions, shown on the page, and can be set with `AGENT_AHT_MIN` and `HANDOFF_SAVED_MIN`.

## What this doesn't tell you

- **Speech recognition.** Everything here is text. Accents, background noise and phone audio are untested.
- **Real callers.** The team wrote every sentence, and the sets are small.
- **Load.** One call at a time, in one process.
- **Real content.** Product answers and rates are samples.
