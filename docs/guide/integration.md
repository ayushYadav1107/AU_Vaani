# Build with the API

## A complete call in Python

Blocks a lost card from start to finish. It needs only `httpx`, which is already in `requirements.txt`.

```python
import httpx

api = httpx.Client(base_url="http://localhost:8000", timeout=30)

def post(path, **body):
    r = api.post(path, json=body)
    r.raise_for_status()
    return r.json()

caller = api.get("/api/demo/callers").json()[0]
turn = post("/api/call/start", caller_number=caller["mobile"])
call = f"/api/call/{turn['call_id']}"
print("Vaani:", turn["reply"])

for line in ["I lost my debit card, please block it", "Permanently", "Yes, go ahead"]:
    print("Caller:", line)
    turn = post(f"{call}/say", text=line)
    if turn["state"]["auth_step"] == "cif":          # she wants the keypad
        turn = post(f"{call}/keypad", digits=caller["cif_last4"])
    print("Vaani:", turn["reply"])

post(f"{call}/end")
post("/api/admin/reset")                             # make the card active again
```

## The same API in JavaScript

Asks for the next EMI. Save it as `call.mjs` and run `node call.mjs`.

```javascript
const base = "http://localhost:8000";
const post = async (path, body = {}) => {
  const r = await fetch(base + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
};

const [caller] = await (await fetch(base + "/api/demo/callers")).json();
let turn = await post("/api/call/start", { caller_number: caller.mobile });
const call = `/api/call/${turn.call_id}`;

turn = await post(`${call}/say`, { text: "Mera next EMI kab hai?" });
if (turn.state.auth_step === "cif") {
  turn = await post(`${call}/keypad`, { digits: caller.cif_last4 });
}
console.log(turn.reply);
await post(`${call}/end`);
```

The API doesn't send CORS headers, so a web page on another address can't call it directly. Call it from your server instead.

## Rules for a good client

1. **Follow `state`, not the wording of the reply.** Replies differ by language. `state.auth_step` and `state.pending` don't.
2. **Send keypad digits only to the keypad endpoint.** If you send them as speech, they are thrown away.
3. **Stop when `ended` is true.** If `transfer` is set, pass its summary to the agent's screen.
4. **Show the citation** when there is one, so people can check the answer.

## Connecting a phone line

This is a plan, not something that is built. The engine takes text and digits and returns text, so a phone provider would sit in front of it without changes to the dialogue or the control layer.

```mermaid
flowchart LR
  p([Phone call]) <--> t[Telephony<br/>provider]
  t -->|audio| stt[Speech<br/>to text]
  t -->|key presses| kp[keypad endpoint]
  stt -->|text| say[say endpoint]
  say --> v[AU Vaani engine]
  kp --> v
  v -->|reply| tts[Text to<br/>speech]
  tts -->|audio| t
  v -->|summary| agent[Agent desktop]
  classDef built fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  class kp,say,v built
```

The purple boxes exist today.

## Connecting a real bank

Replace `backend/mock_bank.py` with a class that has the same methods and calls the bank's systems. Keep `control.py` in front of it. Raise `ServiceUnavailable` when a system doesn't answer, and Vaani's fallback keeps working.
