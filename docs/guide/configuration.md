# Configuration and hosting

Everything works without any configuration. To change something, copy `.env.example` to `.env` and restart the server.

## Settings

| Setting | Default | What it does |
|---|---|---|
| `LLM_PROVIDER` | empty | `openai`, `anthropic` or `bedrock`. Empty means rules only |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | empty, `gpt-4o-mini` | For OpenAI |
| `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` | empty, `claude-haiku-4-5` | For Anthropic |
| `LLM_MAX_CALLS` | 2000 | Stops using the LLM after this many calls, to limit cost |
| `CONFIRM_TTL_SECONDS` | 90 | How long a confirmation stays valid |
| `MAX_AUTH_ATTEMPTS` | 3 | Wrong keypad tries before the call is locked |
| `LOW_CONFIDENCE_LIMIT` | 2 | Sentences not understood before a transfer |
| `AGENT_AHT_MIN`, `HANDOFF_SAVED_MIN` | 4, 1 | Assumptions behind "agent minutes saved" |
| `BANK_LATENCY_MIN_MS`, `BANK_LATENCY_MAX_MS` | 30, 90 | Delay added to each simulated bank call |
| `AUDIT_DB` | `data/audit.db` | Where the audit log is kept |

> [!WARNING]
> Keep API keys in `.env`, which Git ignores, or in your host's environment settings. Never put them in code, commits, screenshots or slides.

## Hosting on Render

`render.yaml` describes one free web service that serves both the API and the web app.

```mermaid
flowchart LR
  gh[GitHub<br/>repository] -->|push| build[Build:<br/>pip install,<br/>npm run build]
  build --> api
  subgraph svc[One web service]
    api[FastAPI] --- files[Built web app]
    api --- db[(audit.db)]
  end
  user([Visitor]) -->|HTTPS| api
  api -.->|optional| llm[LLM provider]
  style svc fill:#efe7fb,stroke:#8f74b8,color:#1b1226
```

1. Push the repository to GitHub.
2. On render.com choose **New**, then **Blueprint**, pick the repository and press **Apply**.
3. When the build finishes, open the address it gives you and check that `/api/health` shows `"ok": true`.
4. To use an LLM, add `LLM_PROVIDER` and the key under **Environment**.

On the free plan the service sleeps after 15 quiet minutes, so the first visit takes about a minute. The audit log starts empty after each restart. Open the link shortly before a presentation and press **Run sample calls** on the dashboard.

## Using your own customer data

Put an Excel file in `data/` with "dummy", "voice" or "customer" in its name. It is loaded instead of the synthetic customers. To check that the columns are recognised:

```bash
python -m backend.data_loader inspect "data/your-file.xlsx"
```

Use synthetic data only. The prototype has no sign-in and no encryption.
