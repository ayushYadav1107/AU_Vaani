# Backend

[← Main README](../README.md) · [The guide](../docs/guide/README.md) · [API reference](../docs/guide/api.md) · [Tests](../tests/README.md)

Python and FastAPI. It understands a sentence, decides what to do, asks the control layer for permission, and writes down every step.

## How the files fit together

```mermaid
flowchart TB
  main[main.py<br/>HTTP API] --> dialogue[dialogue.py<br/>decides what to do]
  dialogue --> nlu[nlu.py<br/>rules]
  dialogue --> llm[llm.py<br/>optional model]
  dialogue --> kb[kb.py<br/>search the files]
  dialogue --> responses[responses.py<br/>what she says]
  dialogue ==>|asks| control{{control.py<br/>allows or refuses}}
  main -->|keypad digits| dialogue
  control ==>|only way in| bank[mock_bank.py<br/>simulated bank]
  bank --> loader[data_loader.py]
  control --> audit[audit.py<br/>masked record]
  dialogue --> audit
  classDef gate fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  class control gate
```

| File | Job | Read more |
|---|---|---|
| `main.py` | The API and its documentation. Serves the built web app | [API reference](../docs/guide/api.md) |
| `dialogue.py` | Answer, ask back, verify, confirm, act or transfer | [How a call works](../docs/guide/call-flow.md) |
| `nlu.py` | Intent, details and language of a sentence, by rules | [Understanding the caller](../docs/guide/understanding.md) |
| `llm.py` | Fallback when the rules find nothing, and phrasing of passages | [Optional LLM](#optional-llm) |
| `kb.py` | BM25 search over `kb/`, and the rate sheet | [The knowledge base](../docs/guide/knowledge-base.md) |
| `control.py` | Verification, allow-list, one-time permission, read-back | [The control layer](../docs/guide/control-layer.md) |
| `mock_bank.py` | Accounts, cards, loans and deposits, simulated | [data/](../data/README.md) |
| `data_loader.py` | Reads the JSON files or an Excel file | [data/](../data/README.md) |
| `audit.py` | Calls and events in SQLite, dashboard totals | [Data and storage](../docs/guide/data-storage.md) |
| `responses.py` | Every sentence Vaani says, in five languages | [Adding a language](../docs/guide/extending.md#adding-a-language) |
| `gujarati.py`, `rajasthani.py` | All replies and words of one language in one file, easy to review | [Adding a language](../docs/guide/extending.md#adding-a-language) |
| `details.py` | Specific questions about the caller's own products, and finding a transaction | [Understanding the caller](../docs/guide/understanding.md) |
| `desk.py` | What an agent sees after a transfer, and the next steps | [The agent desk](../docs/guide/using-the-app.md#the-agent-desk) |
| `compare.py` | The plain LLM bot of the attack test, and the code that judges both | [The attack test](../benchmark/README.md#the-same-attack-on-two-bots) |
| `config.py` | Settings and their defaults | [Configuration](../docs/guide/configuration.md#settings) |

## What is AI and what isn't

| Part | By rules | By a model |
|---|---|---|
| Understanding the caller | Always first, under 1 ms | Only when the rules find nothing |
| Product answers | Search, and sentences written in the file | Rephrases the passage found, if there is no ready-made sentence |
| Verification, permission, actions, masking | Always | Never |

Every turn records which of the two decided and how confident it was. You can see it on the call page and in the audit trail.

## Run it

```bash
python -m uvicorn backend.main:app --reload --port 8000
```

`--reload` restarts it when you change a file. Live calls are kept in memory, so a restart ends them.

## Optional LLM

Copy `.env.example` to `.env`, choose one provider and restart. Without one, Vaani runs on rules alone, which is a fully supported mode.

| Provider | Settings | Default model |
|---|---|---|
| Groq, free plan | `LLM_PROVIDER=groq`, `GROQ_API_KEY` | `openai/gpt-oss-120b` |
| OpenAI, or a service in the same format with `OPENAI_BASE_URL` | `LLM_PROVIDER=openai`, `OPENAI_API_KEY` | `gpt-4o-mini` |
| Anthropic | `LLM_PROVIDER=anthropic`, `ANTHROPIC_API_KEY` | `claude-haiku-4-5` |
| Amazon Bedrock | `LLM_PROVIDER=bedrock`, no key: AWS sign-in or the server's role. Uncomment `boto3` in `requirements.txt` | `apac.amazon.nova-lite-v1:0` |

What the model is given, and what keeps it in bounds:

- It never sees account data or keypad digits, and runs of 3 or more digits are removed from a sentence before it is classified.
- It can only pick from a fixed list of intents, or rephrase one passage. It can't call anything.
- Answers are short: at most 60 tokens for an intent and 200 for a phrase, plus up to 400 for models that think first.
- `/api/health` shows calls and tokens used. `LLM_MAX_CALLS` (2000) is a hard stop, after which she carries on with rules.
- On an error, a slow reply or a used-up free limit, she falls back to rules.
- `python -m backend.llm "account details dikhao"` checks that your key works.

> [!WARNING]
> Keys go in `.env`, which Git ignores, or in your host's environment settings. Never in code, commits, screenshots or slides.

## Security boundaries

| Implemented | Simulated | Not built yet |
|---|---|---|
| The dialogue can only request. `control.py` decides | Verification: the caller's number plus 4 keypad digits | The bank's approved verification |
| One-time permission, tied to the call, the action and its details, valid for 90 seconds | The bank itself | A gateway to real bank systems |
| "Done" only after reading the result back | | Encryption at rest |
| PINs, OTPs and spoken digits discarded and masked | | Sign-in and roles |
| No run of 5 or more digits in the log | | A phone line |

> [!NOTE]
> The outage and reset endpoints are open so that anyone can try the fallback. Whoever has the link can use them. That is fine for made-up data and nothing else.
