# Web app

[← Main README](../README.md) · [The guide](../docs/guide/README.md) · [Using the app](../docs/guide/using-the-app.md) · [Screenshots](../docs/screenshots/README.md)

React 19, TypeScript, Vite and Tailwind. The build is a set of static files that FastAPI serves, so there is one address and one thing to deploy.

## The pages

```mermaid
flowchart LR
  home["/<br/>Home"] -->|click a question| live["/call<br/>Live call"]
  live -->|see the audit trail| dash["/dashboard<br/>Dashboard"]
  docs["/docs<br/>Guide and API"] -->|click a sentence| live
  live -->|a transfer| desk["/desk<br/>Agent desk"]
  home --> docs
  home --> attack["/attack-test<br/>Attack test"]
  home --> dash
  classDef main fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  class live main
```

| File in `src/` | What it is |
|---|---|
| `Home.tsx` | What Vaani does, a replay of a real call, questions to click, seven things to try, an example receipt |
| `Simulator.tsx` | The live call: callers, conversation, keypad, microphone, every decision as it happens |
| `Dashboard.tsx`, `panels.tsx`, `charts.tsx` | Safety checks, what callers wanted and how it ended, friction, unanswered questions, audit trail, CSV export |
| `Desk.tsx` | The agent desk: transfers as they arrive, next steps, the conversation |
| `AttackTest.tsx` | One trick sent to a plain LLM bot and to Vaani |
| `Docs.tsx`, `ApiReference.tsx` | The guide, its diagrams, search, and a form that sends real API requests |
| `Ask.tsx`, `prompts.json` | The suggested questions in five languages |
| `voice.ts` | Microphone, language detection, interruptions, her voice. See [listening and speaking](../docs/guide/voice.md) |
| `Character.tsx` | Vaani as an animated character, her stickers and small effects |
| `ChangeCard.tsx` | The card that locks, or whose switches flip, when a change is confirmed |
| `Receipt.tsx` | The receipt at the end of a call |
| `Tour.tsx` | The guided tour |
| `sample.ts` | The eleven calls behind **Run sample calls** |
| `ui.tsx`, `index.css` | Navigation, small components, colours and type |

## Build it

```bash
cd web
npm ci
npm run build
```

This checks the types and writes `web/dist/`. It needs Node.js 22.12 or newer.

## Work on it

Keep the API running on port 8000, then in a second terminal:

```bash
cd web
npm run dev
```

Open `http://localhost:5173`. Changes show up at once, and API calls are passed on to port 8000.

## Where the docs come from

```mermaid
flowchart LR
  md[docs/guide/*.md] -->|read at build time| docs[Docs pages]
  py[Docstrings and examples<br/>in backend/main.py] -->|/openapi.json| api[API reference]
  md -->|the same files| gh[GitHub]
```

The guide is written once and shown in both places. The API reference is generated from the code, so it can't fall behind. After editing a guide page, build again.

## Choices worth knowing

- **Nothing is loaded from other websites.** Fonts and libraries are part of the build, so the pages work on poor Wi-Fi.
- **Suggestions are tested.** `tests/test_prompts.py` checks that Vaani understands every question in `prompts.json`, in all five languages.
- **Typefaces for two scripts.** Anek and IBM Plex are both drawn for Latin and Devanagari, because every screen mixes them.
- **The character shows the real state.** She listens, thinks, speaks or refuses when the call does, and the panel behind her changes colour with whose turn it is.
- **Colour has meaning.** Each topic has its own colour. Orange starts a call, red means refused, green means checked.
- **Speech is the browser's own.** Chrome and Edge can listen. The browser may send audio to its own speech service.
- **Reduced motion** settings are respected, and the main controls work from the keyboard.
