# Audit trail and privacy

Every call is recorded as a list of events: what was heard, what was understood, which checks ran, what was refused and what was said. You can read it on the dashboard or through the [API](api.md).

## What is stored

Two tables in one SQLite file, `data/audit.db`. [Data and storage](data-storage.md) covers everything else that is kept, and when to move to another database.

```mermaid
erDiagram
  CALLS ||--o{ EVENTS : contains
  CALLS {
    text call_id PK
    real started_at
    text caller_masked "last 4 digits"
    text customer_ref "last 4 digits"
    int verified
    text intents
    text outcome
    text escalation_reason
    text summary
    int turns
    int control_blocks
    real avg_turn_ms
  }
  EVENTS {
    int id PK
    text call_id FK
    real ts
    text kind "nlu, auth, control, tool"
    text label
    text status "ok, info, warn, blocked"
    text detail "JSON"
  }
```

## Where sensitive values go

```mermaid
flowchart LR
  k[Keypad digits] --> c{{Control layer}}
  c -->|compared,<br/>then dropped| e1[Logged as dots]
  s[Spoken PIN<br/>or OTP] --> r[Masked at once]
  r --> e2["My OTP is ••••••"]
  n[Account and<br/>phone numbers] --> l[Last 4 digits]
  l --> e3["••••••1586"]
  e1 --> f[Final filter: no run of<br/>5 or more digits is saved]
  e2 --> f
  e3 --> f
  f --> db[(audit.db)]
  classDef guard fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  class c guard
```

| Data | Transcript | Audit log | LLM |
|---|---|---|---|
| What the caller said | yes | yes, masked | only if the rules didn't understand it or an answer needs phrasing |
| Keypad digits | no | dots only | never |
| Balances and dates in replies | yes | yes, as part of the reply | never |
| Full account or phone numbers | no | no | never |

Balances spoken by Vaani are kept, because an auditor needs to know what the caller was told. A real deployment would add encryption, access control and a retention period. None of these exist yet.

## How to read an audit trail

On the dashboard, **Conversation** shows the words, the keypad and anything refused. **Every decision** shows all events.

| Kind | What it records |
|---|---|
| `caller`, `bot` | The words on both sides |
| `nlu` | What was understood, with confidence, and whether rules or the LLM decided |
| `auth`, `dtmf` | Identity checks and keypad input |
| `control` | A decision by the control layer. `blocked` means refused |
| `tool`, `action` | Calls to the simulated bank |
| `confirm` | A permission was issued, confirmed or cancelled |
| `kb` | A search of the files, with scores |
| `escalation` | Transfer to a person, with the summary |
| `lang`, `redaction`, `dialog`, `system` | Language change, masking, clarifying questions, call status |
