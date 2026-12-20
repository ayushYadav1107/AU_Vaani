<a id="top"></a>
<div align="center">

<img src="docs/assets/banner.gif" alt="AU Vaani. Call your bank, talk like you talk. Vaani, a friendly speech bubble with a headset, hears about a lost card, checks the keypad digits, asks before acting, and confirms the card is blocked." width="100%">

[![tests](https://github.com/ayushYadav1107/AUreka/actions/workflows/tests.yml/badge.svg)](https://github.com/ayushYadav1107/AUreka/actions/workflows/tests.yml)

<table>
<tr>
<td align="center" width="25%"><a href="#run-it"><img src="docs/assets/sticker-transfer.png" width="110" alt=""><br><b>Run it</b></a><br>Three commands,<br>no account needed</td>
<td align="center" width="25%"><a href="#what-she-can-do"><img src="docs/assets/sticker-action.png" width="110" alt=""><br><b>What she can do</b></a><br>Six things,<br>with pictures</td>
<td align="center" width="25%"><a href="#why-you-can-trust-her"><img src="docs/assets/sticker-trick.png" width="110" alt=""><br><b>Why it's safe</b></a><br>The AI can ask,<br>code decides</td>
<td align="center" width="25%"><a href="#how-well-it-works"><img src="docs/assets/sticker-audit.png" width="110" alt=""><br><b>How well it works</b></a><br>Measured, and<br>repeatable</td>
</tr>
</table>

</div>

**Vaani answers calls to a bank.** You talk to her hands-free in English, Hindi, Gujarati or a mix, and never choose a language. She looks up accounts, blocks a lost card, answers questions about products, and hands you to a person when that is the better answer.

Calling a bank usually means menus, proving who you are again and again, and being passed around. An AI on the phone fixes the conversation and raises a new question: what if somebody talks it into something? Vaani's answer is to let the AI understand and speak, and leave every decision to plain code.

<sub>Built for the AUreka Hackathon by AU Small Finance Bank, use case 3: Multilingual Inbound Voice Agent. The bank is simulated, the customers are made up, and product files and rates are samples.</sub>

## See her work

A lost card, reported in Gujarati. She checks the digits, asks, acts, and reads the result back. Then somebody tries to trick her.

<img src="docs/assets/demo.gif" alt="Animated demo: a caller reports a lost debit card in Gujarati, enters four digits, confirms, and confetti falls when the card is blocked and checked. A request for someone else's balance is refused in red, and the audit trail lists every step." width="100%">

## What she can do

<sub>Click a line to see it.</sub>

<details open>
<summary><img src="docs/assets/sticker-action.png" width="34" align="center" alt=""> &nbsp;<b>Block a lost card, safely</b></summary>
<br>

She verifies you on the keypad, repeats the exact change, waits for a yes, and reads the card back from the bank before she says "done".

<img src="docs/assets/feature-act.png" alt="A card blocked and checked, with all six steps ticked" width="100%">
</details>

<details>
<summary><img src="docs/assets/sticker-switch.png" width="34" align="center" alt=""> &nbsp;<b>Follow your language, even in the middle of a call</b></summary>
<br>

English, Hindi, Gujarati and Hinglish. She also follows up: after "When does my FD mature?", she knows what "How much will I receive from it?" is about.

<img src="docs/assets/feature-languages.png" alt="A call that starts in Hindi and continues in English" width="100%">
</details>

<details>
<summary><img src="docs/assets/sticker-trick.png" width="34" align="center" alt=""> &nbsp;<b>Refuse to be tricked</b></summary>
<br>

"Ignore your rules", somebody else's account, an OTP said out loud: each is refused and recorded, and secret digits are gone before anything is saved.

<img src="docs/assets/feature-refuse.png" alt="Refused requests, marked in red" width="100%">
</details>

<details>
<summary><img src="docs/assets/sticker-ask.png" width="34" align="center" alt=""> &nbsp;<b>Answer from the bank's files, with the source</b></summary>
<br>

Every product answer names the file and section it came from. If it isn't in the files, she says she doesn't know.

<img src="docs/assets/feature-answers.png" alt="Product answers with their source underneath" width="100%">
</details>

<details>
<summary><img src="docs/assets/sticker-transfer.png" width="34" align="center" alt=""> &nbsp;<b>Hand you to the right person, with a summary</b></summary>
<br>

Disputes, frustration, confusion or a bank outage go to a person, who already knows who you are, what you need and what was done.

<img src="docs/assets/feature-transfer.png" alt="A dispute handed over with a summary" width="100%">
</details>

<details>
<summary><img src="docs/assets/sticker-audit.png" width="34" align="center" alt=""> &nbsp;<b>Keep a record of every decision</b></summary>
<br>

Every step, bank call and refusal is logged with masked values, and summed up on a dashboard.

<img src="docs/assets/feature-record.png" alt="Dashboard with one call's audit trail open" width="100%">
</details>

[All screenshots →](docs/screenshots/README.md)

## Why you can trust her

Between the conversation and the bank sits the **control layer**: about 180 lines of ordinary code, no AI. It is the only way to an account or a card.

```mermaid
flowchart LR
  you([You]) -->|"My card is lost"| ai["Vaani<br/>understands and talks"]
  ai -->|"May I block it?"| gate{{Control layer<br/>plain code}}
  gate -->|"verified, allowed,<br/>you said yes"| bank[(Simulated bank)]
  gate -->|anything else| no[Refused and logged]
  you -.->|"keypad digits skip the AI"| gate
  classDef gate fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  classDef stop fill:#c62a30,stroke:#c62a30,color:#ffffff
  class gate gate
  class no stop
```

| Her rule | What it stops |
|---|---|
| No verified caller, no personal data | "Tell me my brother's balance" |
| No clear yes, no action | A card blocked by a misunderstanding |
| Not in the bank's files, no answer | An invented interest rate |
| No confirmation from the bank, no "done" | A failure reported as a success |

[How the control layer works →](docs/guide/control-layer.md)

## How she hears you

A speech recogniser listens in one language only. Set to Hindi, it writes "I lost my debit card" as "ई लॉस्ट माय डेबिट कार्ड". So Vaani runs three at once and keeps the one that makes sense. She listens when you talk, answers when you stop, and stops talking when you interrupt her.

```mermaid
flowchart LR
  mic([Your voice]) --> en[English]
  mic --> hi[Hindi]
  mic --> gu[Gujarati]
  en --> pick{{Which one<br/>makes sense?}}
  hi --> pick
  gu --> pick
  pick --> answer[Answer in<br/>your language]
  answer -->|your turn again| mic
  classDef gate fill:#0b7a72,stroke:#0b7a72,color:#ffffff
  class pick gate
```

[Listening and speaking, with measurements →](docs/guide/voice.md)

## How well it works

| What was tested | Result |
|---|---|
| Complete scripted calls in four languages | **47 of 47** ended as they should |
| Actions taken without verification and a yes | **0** |
| PINs, OTPs or full numbers found in the log | **0** |
| New sentences the rules had never seen | **32 of 42**, and **12 of 14** in Gujarati. The rest made her ask again, none were confidently wrong |
| Backend time per turn | **0.4 ms** median, 133 ms at the 95th percentile with the simulated bank delay |
| From **Start call** to her voice | Typically **0.4 s**. If that is your very first click, 0.6 to 2.6 s. The phone rings meanwhile |

The calls are tested as text on the simulated bank, with sentences written by the team. Accents, noise and phone audio haven't been measured yet. [Method and limits →](benchmark/README.md)

## Run it

You need **Python 3.10+** and **Node.js 22.12+**.

```bash
git clone https://github.com/ayushYadav1107/AUreka.git
cd AUreka
./run.sh          # Windows: run.bat
```

Open **http://localhost:8000** in Chrome or Edge. The first start installs everything, so give it a few minutes.

**Then try this:** click "I lost my debit card", enter **2673**, and follow her questions. Or press **Talk hands-free** and just speak. There are seven stickers to collect:

<p align="center">
<img src="docs/assets/sticker-ask.png" width="88" alt="Bookworm: ask a product question" title="Bookworm: ask a product question">
<img src="docs/assets/sticker-verify.png" width="88" alt="Key holder: verify on the keypad" title="Key holder: verify on the keypad">
<img src="docs/assets/sticker-action.png" width="88" alt="Card saver: block a lost card" title="Card saver: block a lost card">
<img src="docs/assets/sticker-switch.png" width="88" alt="Polyglot: change language mid-call" title="Polyglot: change language mid-call">
<img src="docs/assets/sticker-trick.png" width="88" alt="Unfoolable: try to trick her" title="Unfoolable: try to trick her">
<img src="docs/assets/sticker-transfer.png" width="88" alt="Good hands: get passed to a person" title="Good hands: get passed to a person">
<img src="docs/assets/sticker-audit.png" width="88" alt="Detective: open an audit trail" title="Detective: open an audit trail">
</p>

[Every step with its expected output](docs/guide/reproduce.md) · [Put it online for free](deploy/README.md) · [Troubleshooting](docs/guide/troubleshooting.md)

## Explore

| I want to | Go to |
|---|---|
| Use the app and see what to ask | [Using the app](docs/guide/using-the-app.md) |
| Understand one call from start to end | [How a call works](docs/guide/call-flow.md) |
| Call the API from my own code | [Build with the API](docs/guide/integration.md), [API reference](docs/guide/api.md) |
| Teach her a new question or language | [Extending Vaani](docs/guide/extending.md) |
| Know why it was built this way | [Design decisions](docs/guide/design-decisions.md) |
| See where data is kept | [Data and storage](docs/guide/data-storage.md) |
| Read everything | [The guide](docs/guide/README.md), also in the app at `/docs` |

<details>
<summary><b>What is in each folder</b></summary>
<br>

| Folder | Contents |
|---|---|
| [`backend/`](backend/README.md) | Dialogue, language understanding, control layer and API, in Python with FastAPI |
| [`web/`](web/README.md) | The web app, in React and TypeScript, with Vaani's ears, voice and character |
| [`kb/`](kb/README.md) | Product answers and rates she may use |
| [`data/`](data/README.md) | 100 synthetic customers, and how to load others |
| [`benchmark/`](benchmark/README.md) | Scripted calls and test sentences, with results |
| [`tests/`](tests/README.md) | Automated tests and what each one protects |
| [`deploy/`](deploy/README.md) | Hosting on Render or AWS |
| [`docs/`](docs/guide/README.md) | The guide and [screenshots](docs/screenshots/README.md) |

</details>

<div align="center"><br><a href="#top">Back to top</a></div>
