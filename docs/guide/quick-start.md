# Quick start

The shortest way to a running app. For every step with its expected output, see [reproduce this project](reproduce.md).

You need **Python 3.10 or newer** and **Node.js 22.12 or newer**. Use **Chrome or Edge** if you want to speak; other browsers can type.

## Run it on Windows

Double-click `run.bat`. On the first run it creates a virtual environment, installs what it needs, builds the web app and opens it in your browser.

## Run it on macOS or Linux

```bash
./run.sh
```

## Run it step by step

```bash
pip install -r requirements.txt
cd web && npm ci && npm run build && cd ..
python -m uvicorn backend.main:app --port 8000
```

Then open `http://localhost:8000`. Build the web app again whenever you change something in `web/` or `docs/guide/`.

| Page | Address |
|---|---|
| Home | `http://localhost:8000` |
| Live call | `http://localhost:8000/call` |
| Dashboard | `http://localhost:8000/dashboard` |
| Docs | `http://localhost:8000/docs` |
| Plain Swagger UI | `http://localhost:8000/swagger` |

## Make your first call

1. Open **Live call**. Krishna Verma is already selected as the caller.
2. Click **What's my account balance?** The call starts and Vaani asks for 4 digits.
3. Enter **2673** on the keypad. The digits for each caller are shown under the caller list.
4. Krishna has two accounts, so she asks which one. Click **All accounts**.
5. When you are finished, press **End call**, then **See the audit trail**.

## Make the same call from a terminal

Start a call and copy the `call_id` from the reply:

```bash
curl -X POST http://localhost:8000/api/call/start \
  -H "Content-Type: application/json" \
  -d '{"caller_number": "8505331586"}'
```

Then use that ID to say something:

```bash
curl -X POST http://localhost:8000/api/call/CALL_ID/say \
  -H "Content-Type: application/json" \
  -d '{"text": "Which account has zero balance?"}'
```

A complete script is on the [build with the API](integration.md) page.
