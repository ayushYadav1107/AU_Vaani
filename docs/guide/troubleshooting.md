# Troubleshooting

## The page says "UI not built"

The web app hasn't been built on this machine. Run:

```bash
cd web && npm ci && npm run build
```

## The page looks old after an update

Build the web app again with the command above, restart the server, then reload the page with `Ctrl` + `Shift` + `R`.

## The Start call button stays grey, or the dashboard says "Server not reachable"

The API isn't running. Start it from the project folder:

```bash
python -m uvicorn backend.main:app --port 8000
```

If port 8000 is taken, choose another, for example `--port 8010`.

## The microphone doesn't work

- Use Chrome or Edge.
- Allow the microphone when the browser asks. To change your answer, click the icon left of the address.
- The address must be `localhost` or start with `https://`.
- Typing always works.

## She writes English down in Hindi letters

**Listen for** is set to one language. Choose **Automatic**.

## She interrupts herself

Her voice from the speakers reaches the microphone. Use headphones or turn the volume down.

## Vaani doesn't speak

- Check that **Read replies aloud** is on.
- Browsers stay silent until you have clicked something on the page.
- Hindi and Gujarati need a Hindi voice. Chrome brings one that works online. Otherwise add one on Windows under Settings, Time & language, Speech.

## She keeps asking for digits

She needs the keypad. Digits that are spoken or typed as a message are thrown away on purpose. Press **Enter the 4 digits for me** above the message box, or use the digits shown under the caller list.

## The card is already blocked

An earlier call blocked it. Reset the demo:

```bash
curl -X POST http://localhost:8000/api/admin/reset
```

## "Unknown call" from the API

The server was restarted, so the live call is gone. Start a new one. Calls you already made are still in the dashboard.

## Every balance question ends in a transfer

The simulated outage is on. Switch off **Core-banking outage** on the call page.
