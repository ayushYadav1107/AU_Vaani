# What AU Vaani is

AU Vaani is a voice agent that answers calls to a bank. A caller speaks English, Hindi, Rajasthani, Gujarati or a mix. Vaani works out what they need, checks who they are, answers or acts, and hands the call to a person when that is the better choice.

It is a working prototype for the AUreka Hackathon, use case 3 (multilingual inbound voice agent). The bank behind it is simulated and every customer is made up.

## The parts and how they connect

```mermaid
flowchart TB
  caller([Caller]) -->|voice, text<br/>or keypad| ui[Web app]
  ui -->|text| dlg[Dialogue manager]
  ui -->|digits only| ctl{{Control layer}}
  dlg <--> nlu[Language<br/>understanding]
  dlg <--> kb[(Knowledge<br/>files)]
  nlu -.->|only when unsure| llm[LLM, optional]
  kb -.->|phrase a passage| llm
  dlg -->|asks for a lookup<br/>or an action| ctl
  ctl -->|the only way in| bank[(Simulated bank)]
  dlg --> audit[(Audit log)]
  ctl --> audit
  audit --> dash[Dashboard]
  audit -->|transfers| desk[Agent desk]
  classDef guard fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  class ctl guard
```

The purple box is the idea the whole project rests on: **the AI can ask, but plain code decides**. No part of the system can read an account or change a card except through the control layer.

| Part | What it does | File |
|---|---|---|
| Web app | Microphone, keypad, transcript, agent desk, dashboard, these docs | `web/` |
| Dialogue manager | Decides to answer, ask back, verify, confirm, act or transfer | `backend/dialogue.py` |
| Language understanding | Finds the intent, details and language of a sentence | `backend/nlu.py`, `backend/llm.py` |
| Knowledge base | Searches product files and the rate sheet | `backend/kb.py`, `kb/` |
| Control layer | Verification, permission, confirmation, masking | `backend/control.py` |
| Simulated bank | Accounts, cards, loans and deposits of the dummy customers AU Bank provided | `backend/mock_bank.py` |
| Audit log | Masked record of every call and decision | `backend/audit.py` |
| Agent desk | Shows a transferred call to a person, with next steps | `backend/desk.py` |

## What a caller can do

| Kind of request | Example | What it takes |
|---|---|---|
| Product question | "Which account has zero balance?" | Nothing. The answer shows its source file |
| Personal information | "Mera next EMI kab hai?" | Verification on the keypad |
| Action | "I lost my debit card, please block it" | Verification, then a clear yes |
| A person | "Galat debit hua hai, complaint karni hai" | Nothing. The agent receives a summary |

## Where to go next

- New here? Make your first call with the [quick start](quick-start.md).
- Curious how she hears you? [Listening and speaking](voice.md).
- Want to know what you can say? See [using the app](using-the-app.md).
- Reviewing the design? Read [how a call works](call-flow.md), then [the control layer](control-layer.md).
- Building on it? Go to the [API reference](api.md) or [extend it](extending.md).
- An unfamiliar word? Check the [glossary](glossary.md).
