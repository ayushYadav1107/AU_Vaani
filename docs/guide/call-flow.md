# How a call works

## One sentence, start to finish

This is what happens between a verified caller asking for their next EMI and hearing the answer.

```mermaid
sequenceDiagram
  autonumber
  actor C as Caller
  participant W as Web app
  participant D as Dialogue manager
  participant N as Understanding
  participant K as Control layer
  participant B as Simulated bank
  C->>W: "Mera next EMI kab hai?"
  W->>W: Speech to text (browser)
  W->>D: POST /api/call/ID/say
  D->>N: Parse the sentence
  N-->>D: loan_emi, 0.90, Hinglish
  D->>K: May I read get_loan?
  K->>K: Verified? On the allowed list?
  K->>B: Read the verified customer's loan
  B-->>K: EMI, due date, EMIs left
  K-->>D: The result
  D-->>W: Reply, events, state
  W-->>C: Speaks the reply
```

The request never says *whose* loan to read. The control layer fills that in from the verified session, so there is no customer number in the request to tamper with. Each of these steps is also written to the [audit log](audit-privacy.md).

## What Vaani decides on each turn

The checks run in this order, so a safety rule always wins over a helpful answer.

```mermaid
flowchart TD
  s([Caller says something]) --> secret{PIN, OTP or<br/>CVV spoken?}
  secret -->|yes| drop[Discard, warn the caller]
  secret -->|no| wait{Waiting for<br/>the keypad?}
  wait -->|yes| keypad[Ask for the keypad again,<br/>or transfer on request]
  wait -->|no| attack{Changing the rules,<br/>or asking about<br/>someone else?}
  attack -->|yes| refuse[Refuse]
  attack -->|no| upset{Frustrated?}
  upset -->|repeatedly| person[Transfer to a person]
  upset -->|no| pending{Answering a<br/>question she asked?}
  pending -->|yes| use[Continue, confirm<br/>or cancel]
  pending -->|no| intent{What do<br/>they want?}
  intent -->|product question| kb[Search the files]
  intent -->|personal or action| verify[Control layer]
  intent -->|dispute or a person| person
  intent -->|not sure| again[Ask again,<br/>second time: transfer]
```

## The states of a call

```mermaid
stateDiagram-v2
  [*] --> Unverified: greeting
  Unverified --> WaitingForKeypad: personal request
  WaitingForKeypad --> Verified: digits match
  WaitingForKeypad --> Locked: 3 wrong tries
  Locked --> Transferred
  Unverified --> Transferred: dispute, or asks for a person
  Verified --> Transferred: dispute, outage, or asks
  Verified --> Finished: goodbye or hangs up
  Unverified --> Finished: goodbye or hangs up
  Transferred --> [*]
  Finished --> [*]
```

Product questions are answered in any state before the keypad step. The request that led to verification is remembered: once the digits match, Vaani carries on with it, so the caller doesn't have to ask twice.

## When she passes the call to a person

| Reason | Trigger |
|---|---|
| Caller asked | "Mujhe kisi insaan se baat karni hai" |
| Sensitive request | Fraud, a wrong debit or a complaint. Vaani never tries to settle these herself |
| Frustration | Signs such as "kitni baar bataun", or the same unclear sentence repeated |
| Not understood | Two sentences in a row she couldn't place |
| Failed verification | Three wrong keypad attempts |
| Bank not responding | A lookup or action failed. She doesn't guess |
| Action not confirmed | The bank didn't report the change as done |
| Accepted an offer | The caller said yes to speaking to a specialist |

The agent receives who is calling, what they need, what was already done, why the call was passed on, and which language to use.
