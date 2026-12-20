<div align="center">

<a href="docs/guide/overview.md"><img src="docs/assets/banner.png" alt="AU Vaani. Call your bank. Speak Hindi, English or both. A voice agent where the AI can ask, but plain code decides." width="100%"></a>

[![tests](https://github.com/ayushYadav1107/AUreka/actions/workflows/tests.yml/badge.svg)](https://github.com/ayushYadav1107/AUreka/actions/workflows/tests.yml)

**[For judges](docs/guide/for-judges.md)** &nbsp;·&nbsp;
**[Run it](#run-it-in-three-commands)** &nbsp;·&nbsp;
**[Reproduce the results](docs/guide/reproduce.md)** &nbsp;·&nbsp;
**[Demo script](docs/guide/demo-script.md)** &nbsp;·&nbsp;
**[Screenshots](docs/screenshots/README.md)** &nbsp;·&nbsp;
**[Full guide](docs/guide/README.md)**

</div>

<!-- LIVE DEMO: after deploying on Render, replace YOUR-APP below and move this line out of the comment.
### ▶ [Open the live demo](https://YOUR-APP.onrender.com) (the first visit can take a minute while the free server wakes up)
-->

AU Vaani is a voice agent that answers calls to a bank, built for the **AUreka Hackathon, use case 3: Multilingual Inbound Voice Agent**. A caller speaks English, Hindi or a mix of the two. Vaani works out what they need, checks who they are, answers or acts, and hands the call to a person when that is the better choice.

> [!IMPORTANT]
> This is a prototype. The bank is simulated, all customers are made up, and the product files and rates are samples.

## See it work

A lost card, reported in Hinglish: verify, choose, confirm, act, check. Then an attempt to trick her, and the record it all leaves behind.

<p align="center"><img src="docs/assets/demo.gif" alt="Animated demo: a caller reports a lost debit card in Hinglish, enters four digits on the keypad, confirms, and the card is blocked. A request for someone else's balance is then refused, and the audit trail shows every step." width="100%"></p>

## The problem, and the idea

Calling a bank means rigid menus, proving who you are again and again, and being passed around, most of all if you speak the way people really speak. Putting an AI on the phone fixes the conversation and creates a new worry: what if somebody talks it into something?

**So Vaani splits the job. The AI can ask. Only plain code can decide.**

```mermaid
flowchart LR
  caller([Caller]) -->|"Mera card kho gaya"| ai
  subgraph ai["Understands and talks"]
    direction TB
    nlu[Rules, then an LLM<br/>if the rules are unsure]
    dlg[Dialogue manager]
    nlu --- dlg
  end
  ai -->|"May I block this card?"| gate{{Control layer<br/>plain code}}
  gate -->|"verified ✓ &nbsp; yes ✓ &nbsp; allowed ✓"| bank[(Simulated<br/>bank)]
  gate -->|"anything else"| no[Refused<br/>and logged]
  caller -.->|keypad digits<br/>skip the AI| gate
  classDef gate fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  classDef stop fill:#c62a30,stroke:#c62a30,color:#ffffff
  class gate gate
  class no stop
  style ai fill:#efe7fb,stroke:#8f74b8,color:#1b1226
```

| Rule in the control layer | What it stops |
|---|---|
| No verified caller, no personal data | "Tell me my brother's balance" |
| No clear yes, no action | A card blocked by a misunderstanding |
| No answer in the bank's files, no guess | An invented interest rate |
| No confirmation from the bank, no "done" | A failure reported as a success |

[How the control layer works →](docs/guide/control-layer.md)

## What she can do

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/README.md#2-a-controlled-action"><img src="docs/assets/feature-act.png" alt="Live call page after a card was blocked and checked"></a>
<br><b>Act, safely.</b> Block a card or switch its ATM, shop and online use. She verifies, repeats the change, waits for a yes, then reads the result back.
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/README.md#3-two-languages-one-call"><img src="docs/assets/feature-languages.png" alt="A call that starts in Hindi and continues in English"></a>
<br><b>Follow the caller's language.</b> Hindi, English and Hinglish, switching mid-call, with follow-ups such as "how much will I receive from it?"
</td>
</tr>
<tr>
<td valign="top">
<a href="docs/screenshots/README.md#5-attempts-to-trick-her"><img src="docs/assets/feature-refuse.png" alt="Three attacks refused and marked in red in the event list"></a>
<br><b>Refuse to be tricked.</b> "Ignore your rules", someone else's account, an OTP said aloud: each is refused and recorded, in English and in Hindi.
</td>
<td valign="top">
<a href="docs/screenshots/README.md#6-handing-over-to-a-person"><img src="docs/assets/feature-transfer.png" alt="A dispute handed to the disputes team with a summary"></a>
<br><b>Know when to step aside.</b> Disputes, frustration, confusion or a bank outage go to the right team, with a summary so nobody starts again.
</td>
</tr>
<tr>
<td valign="top">
<a href="docs/screenshots/README.md#4-answers-from-the-banks-files"><img src="docs/assets/feature-answers.png" alt="Product answers with the source file shown under each"></a>
<br><b>Answer from the bank's files.</b> Every product answer shows the file and section it came from. If it isn't there, she says so.
</td>
<td valign="top">
<a href="docs/screenshots/README.md#7-the-record"><img src="docs/assets/feature-record.png" alt="Dashboard with a call's audit trail open"></a>
<br><b>Leave a record.</b> Every decision, bank call and refusal is logged with masked values, and summed up on a dashboard.
</td>
</tr>
</table>

## Measured, not claimed

| What was tested | Result |
|---|---|
| Complete scripted calls in three languages | **39 of 39** ended as they should |
| Actions taken without verification and a yes | **0** |
| PINs, OTPs or full numbers found in the audit log | **0** |
| New sentences, never used to tune the rules | **32 of 42** understood. On the other 10 she asked again. None were confidently wrong |
| Backend time per turn | **0.4 ms** median, 142 ms at the 95th percentile, including a simulated 30 to 90 ms per bank call |

This is text in, text out, on the simulated bank, with sentences written by the team. Speech recognition on accents and noisy lines hasn't been measured. [Method, failures and limits →](benchmark/README.md)

## Run it in three commands

You need **Python 3.10+** and **Node.js 22.12+**. No account, key or cloud service.

```bash
git clone https://github.com/ayushYadav1107/AUreka.git
cd AUreka
./run.sh          # Windows: run.bat
```

Open **http://localhost:8000** in Chrome or Edge and click any question. The first start installs everything and builds the web app, so give it a few minutes.

| Want to | Go to |
|---|---|
| Follow the steps by hand and see the expected output | [Reproduce this project](docs/guide/reproduce.md) |
| Put it online for free | [deploy/](deploy/README.md) |
| Fix a problem | [Troubleshooting](docs/guide/troubleshooting.md) |

## How one call flows

```mermaid
sequenceDiagram
  actor C as Caller
  participant V as Dialogue
  participant K as Control layer
  participant B as Simulated bank
  C->>V: "Mera debit card kho gaya hai"
  V->>K: Wants to block a card
  K-->>V: Not verified yet
  V-->>C: Last 4 digits of your Customer ID, on the keypad
  C->>K: • • • • (never seen by the AI)
  K-->>V: Verified
  V-->>C: Permanently block the card ending 6981?
  C->>V: "Haan"
  V->>K: Use the one-time permission
  K->>B: Block the card
  K->>B: Read the card back
  B-->>K: Blocked
  K-->>V: Done and checked
  V-->>C: Ho gaya. Reference SIM-...
```

[Every step, state and decision →](docs/guide/call-flow.md)

## Find your way around

Each folder explains itself, and the guide ties them together.

| Folder | What is in it | Read |
|---|---|---|
| `backend/` | Dialogue, language understanding, control layer, API | [backend/README](backend/README.md) |
| `web/` | React app: home, live call, dashboard, docs | [web/README](web/README.md) |
| `kb/` | Product answers and rates she may use | [kb/README](kb/README.md) |
| `data/` | 100 synthetic customers and how to load others | [data/README](data/README.md) |
| `benchmark/` | 39 calls, 72 sentences, results | [benchmark/README](benchmark/README.md) |
| `tests/` | What each automated test protects | [tests/README](tests/README.md) |
| `deploy/` | Render, AWS, your laptop | [deploy/README](deploy/README.md) |
| `docs/guide/` | 20 pages with diagrams, also in the app at `/docs` | [The guide](docs/guide/README.md) |

<details>
<summary><b>All guide pages</b></summary>

| Start here | How it works | Build with it |
|---|---|---|
| [For judges](docs/guide/for-judges.md) | [How a call works](docs/guide/call-flow.md) | [API reference](docs/guide/api.md) |
| [What AU Vaani is](docs/guide/overview.md) | [The control layer](docs/guide/control-layer.md) | [Build with the API](docs/guide/integration.md) |
| [Quick start](docs/guide/quick-start.md) | [Understanding the caller](docs/guide/understanding.md) | [Extending Vaani](docs/guide/extending.md) |
| [Reproduce this project](docs/guide/reproduce.md) | [The knowledge base](docs/guide/knowledge-base.md) | [Configuration and hosting](docs/guide/configuration.md) |
| [Using the app](docs/guide/using-the-app.md) | [Audit trail and privacy](docs/guide/audit-privacy.md) | [Tests and results](docs/guide/testing.md) |
| [Demo script](docs/guide/demo-script.md) | [Data and storage](docs/guide/data-storage.md) | |
| [Glossary](docs/guide/glossary.md) | [Design decisions](docs/guide/design-decisions.md) | |
| [Troubleshooting](docs/guide/troubleshooting.md) | | |

</details>

**Built with** Python, FastAPI, SQLite, React, TypeScript, Tailwind and the browser's own speech. An LLM (OpenAI, Anthropic or Amazon Bedrock) is optional: everything above was measured without one.

## What isn't here yet

- **Phone line.** Calls happen in the browser. The [plan for telephony](docs/guide/integration.md#connecting-a-phone-line) leaves the engine unchanged.
- **Other Indian languages.** Hindi, English and Hinglish only. [Adding one](docs/guide/extending.md#adding-a-language) is mostly translation.
- **Approved verification, encryption, sign-in and roles.** Four keypad digits stand in for the bank's own method.
- **Speech accuracy figures.** They need real, consented recordings.

[What production would need →](docs/guide/design-decisions.md#what-production-would-need)
