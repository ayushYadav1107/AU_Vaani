# Design decisions

The choices that shaped the project, what else was considered, and what each one costs.

## The AI asks, code decides

**Chosen:** the dialogue side can only request a lookup or an action. A separate layer of plain code allows or refuses it.

**Instead of:** giving a language model the bank functions as tools and telling it in a prompt to be careful.

**Why:** a prompt is advice. A clever caller can argue with it. An `if` statement can't be argued with, and it can be read in an audit.

**Cost:** every new kind of request needs a few lines of code, not just a better prompt. [Extending Vaani](extending.md) shows how many.

## Rules first, model second

**Chosen:** rules handle the sentences people say most. A model is asked only when the rules find nothing.

**Instead of:** sending every sentence to a model.

| | Rules first | Model for everything |
|---|---|---|
| Time to understand | Under 1 ms | A network round trip |
| Cost per call | None for most | Every turn |
| Same input, same result | Always | Usually |
| Unusual phrasing | Asks again, or asks the model | Better |
| Works without internet | Yes | No |

**Cost:** the rules need upkeep, and they miss phrasings a model would catch. On new sentences they understood 32 of 42. With a free LLM behind them it was [42 of 42](../../benchmark/README.md#what-a-free-llm-adds), while the LLM alone got 40 and was sure of itself both times it was wrong. Putting the bank's rules in a prompt instead of code was [tested too](../../benchmark/README.md#the-same-attack-on-two-bots).

## Keypad for identity, never speech

**Chosen:** verification digits are typed, and go straight to the control layer.

**Why:** spoken digits end up in recordings, transcripts and model prompts, and can be overheard. Typed ones end up nowhere.

**Cost:** one more step for the caller. It only comes when personal data is needed.

## Say the change back, then read the result back

**Chosen:** before an action Vaani repeats it and waits for a yes. After it she checks the card's new state before saying "done".

**Why:** the first catches misunderstanding, the second catches a bank system that failed quietly.

**Cost:** one extra question and one extra lookup per action.

## No guessing

**Chosen:** product answers come only from the bank's files, with the source shown. Below a match score of 2.0 she says she doesn't know.

**Instead of:** letting a model answer from general knowledge.

**Cost:** some questions go unanswered that a chatbot would have had a go at. In a bank that is the right way round.

## SQLite for the record

**Chosen:** one file, no server to run. [Data and storage](data-storage.md) compares it with PostgreSQL, MySQL and MongoDB.

**Cost:** one server process, and records are lost when a free host resets its disk.

## Speech in the browser

**Chosen:** the browser's own speech recognition and voices.

**Why:** free, nothing to install, and good enough to show the conversation.

Several recognisers listen at once, so callers never choose a language. [How](voice.md)

**Cost:** it works only in Chrome and Edge, quality depends on the device, and it says little about how phone audio would do.

## One web service

**Chosen:** FastAPI serves the API and the built React app from one address.

**Why:** one thing to deploy, no cross-site setup, and it fits a free plan.

**Cost:** the two can't be scaled separately. That doesn't matter at this size.

## What production would need

| Area | Today | Needed |
|---|---|---|
| Verification | Caller ID and 4 digits | The bank's approved method |
| Phone line | Browser | A telephony provider with streaming speech |
| Bank systems | Simulated | The bank's APIs behind the same control layer |
| Access | Open, synthetic data | Sign-in and roles, above all for the dashboard and the admin endpoints |
| Records | SQLite, masked | PostgreSQL, encryption, retention rules |
| Scale | One process, calls in memory | Shared live-call state |
| Speech quality | Not measured | Error rate per language on real, consented recordings |
