# API reference

Everything the web app does goes through this HTTP API, so you can do it too. Requests and replies are JSON. There is no sign-in, because the data is synthetic.

| | |
|---|---|
| Base address | `http://localhost:8000`, or your own server |
| Format | JSON, UTF-8. Send `Content-Type: application/json` with every POST that has a body |
| Machine-readable description | [`/openapi.json`](/openapi.json), also shown in [Swagger UI](/swagger) |

## The order of calls

```mermaid
sequenceDiagram
  participant Y as Your app
  participant V as AU Vaani API
  Y->>V: POST /api/call/start
  V-->>Y: call_id and the greeting
  loop until "ended" is true
    Y->>V: POST /api/call/ID/say
    V-->>Y: reply, state, events
    opt state.auth_step is set
      Y->>V: POST /api/call/ID/keypad
      V-->>Y: verified, original request continues
    end
  end
  opt the caller hangs up first
    Y->>V: POST /api/call/ID/end
  end
  Y->>V: GET /api/calls/ID
  V-->>Y: the full audit trail
```

## What comes back from every turn

`start`, `say` and `keypad` all return the same shape.

| Field | Type | Meaning |
|---|---|---|
| `call_id` | string | Use it in every later request |
| `reply` | string | What Vaani says |
| `lang` | `en`, `hi`, `hinglish`, `gu`, `raj` | Language of the reply. Choose the voice with it |
| `state.auth` | `unverified`, `verified`, `locked` | Whether the caller has proved who they are |
| `state.auth_step` | `mobile`, `cif` or null | Digits she is waiting for on the keypad |
| `state.pending` | `auth`, `slot`, `confirm` or null | What she is waiting for |
| `state.slot` | `account`, `card_kind`, `block_type`, `channels`, `onoff` or null | Which detail she asked about |
| `state.pace` | number | Speaking speed the caller asked for. 1 is normal |
| `state.language_asked` | language or null | Set when the caller asked for a language |
| `state.action_stage` | `proposed`, `confirmed`, `executed`, `verified` or null | Progress of an action |
| `state.done` | list | What has been completed so far, in words, with reference numbers |
| `events` | list | Every decision in this turn, in order |
| `citation` | object or null | File and section behind a knowledge answer |
| `transfer` | object or null | Department and summary when the call goes to a person |
| `latency_ms` | number | Time spent in the backend |
| `ended` | boolean | Stop when this is true |

## Errors

| Status | When | What to do |
|---|---|---|
| 404 | Unknown `call_id` | Start a new call. Live calls are kept in memory and disappear when the server restarts |
| 422 | A field is missing or has the wrong type | Read `detail`, which names the field |
| 503 | Only on web pages, when the web app hasn't been built | Run the [build step](quick-start.md#run-it-step-by-step) |

A failure in the simulated bank is not an HTTP error. You get a normal reply in which Vaani explains the problem and transfers the call.

> [!TIP]
> On the running app, every endpoint is listed below with a **Send request** button that calls that server. Send *Start a call* first: its `call_id` is filled in for the others.
