# Configuration and hosting

Everything works without any configuration. To change something, copy `.env.example` to `.env` and restart the server.

## Settings

| Setting | Default | What it does |
|---|---|---|
| `LLM_PROVIDER` | empty | `groq`, `openai`, `anthropic` or `bedrock`. Empty means rules only |
| `GROQ_API_KEY`, `GROQ_MODEL` | empty, `openai/gpt-oss-120b` | For Groq, which has a free plan |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | empty, `gpt-4o-mini` | For OpenAI |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | For other services that use the OpenAI format |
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

## A free LLM

Vaani works without one. With one, she also understands many sentences her rules don't know. [Groq](https://console.groq.com) has a free plan that fits, because only the sentences the rules miss are sent.

1. Create a key at [console.groq.com/keys](https://console.groq.com/keys).
2. Put it into a file named `.env` in the project folder:

   ```bash
   LLM_PROVIDER=groq
   GROQ_API_KEY=your-key
   ```

3. Check it, then restart the server:

   ```bash
   python -m backend.llm "account details dikhao"
   ```

In December 2026 Groq listed 10 requests a minute and 100 a day for this model. When the limit is used up, Vaani carries on with her rules and asks the caller again. Groq states that it doesn't keep requests by default. Digits are removed before anything is sent.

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

On the free plan the service sleeps after 15 quiet minutes, so the first visit takes about a minute. The audit log starts empty after each restart. **Run sample calls** on the dashboard fills it again.

## Using your own customer data

The Excel file AU Bank provided is in `data/`. Any file there with "dummy", "voice" or "customer" in its name is loaded instead of the synthetic customers. Set `DATA_SOURCE=synthetic` to use those. To check that the columns are recognised:

```bash
python -m backend.data_loader inspect "data/your-file.xlsx"
```

Use synthetic data only. The prototype has no sign-in and no encryption.
