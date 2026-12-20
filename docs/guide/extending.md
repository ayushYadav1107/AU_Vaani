# Extending Vaani

## What do you want to add?

| Goal | Where | Code needed? |
|---|---|---|
| A product answer | A section in `kb/`. See [the knowledge base](knowledge-base.md#add-your-own-content) | No |
| A new or changed rate | A row in `kb/rates.csv` | No |
| Other words for something she already does | A pattern in `backend/nlu.py` | One line |
| Different wording of a reply | `backend/responses.py` | One line per language |
| A new personal question | The worked example below | About 20 lines |
| A new action | [Adding an action](#adding-an-action) | More, on purpose |
| Another language | [Adding a language](#adding-a-language) | Mostly translation |

## A worked example: "Is my card active?"

Vaani can block a card but can't yet tell you whether it works. This adds that in three of her languages. Each step was run against this version of the code.

```mermaid
flowchart LR
  a[1. Recognise it<br/>nlu.py] --> b[2. Write the reply<br/>responses.py]
  b --> c[3. Handle it<br/>dialogue.py]
  c --> d[4. Tell the LLM<br/>llm.py]
  d --> e[5. Test it]
```

**1. Recognise it.** In `backend/nlu.py`, add a pattern to `PATTERNS`, above `"greet"`:

```python
    "card_status": [r"\bcard\b.*\b(active|working|status)\b", r"कार्ड.*(चालू|एक्टिव) है"],
```

and use it in `parse`, above the line that checks `card_block`:

```python
    if s["card_status"]:
        return pick("card_status", 0.9)
```

**2. Write the reply.** In `backend/responses.py`, inside `T`:

```python
    "card_status": {"en": "Your debit card ending {last4} is {status}.",
                    "hinglish": "Aapka debit card ending {last4} abhi {status} hai.",
                    "hi": "आपके डेबिट कार्ड, अंतिम अंक {last4}, की स्थिति: {status}।"},
```

**3. Handle it.** In `backend/dialogue.py`, add `"card_status"` to `PERSONAL`, add `"card_status": self._card_status` to the handler table in `_personal`, and write the handler next to the others:

```python
    @_guard
    def _card_status(self, s, r, slots):
        card = self._read(s, "get_debit_card").data
        s.done.append("Shared debit card status")
        return R.say("card_status", s.lang, last4=R.last4_spoken(card["last4"]),
                     status=card["status"]) + R.say("anything_else", s.lang)
```

**4. Tell the LLM.** Add `"card_status"` to `INTENTS` in `backend/llm.py`, so the model can choose it when the rules are unsure.

**5. Test it.** Save this as `tests/test_card_status.py`:

```python
import pytest
from tests.test_journeys import call, env, kinds


@pytest.mark.parametrize("text", [
    "Is my debit card active?", "Mera debit card working hai kya?", "मेरा कार्ड चालू है क्या?"])
def test_card_status_needs_verification_then_answers(env, text):
    engine, _, caller = env
    _, out = call(engine, caller, text)
    assert out[-1]["state"]["auth_step"] == "cif" and not kinds(out, "tool")
    _, out = call(engine, caller, text, "#CIF")
    assert "Active" in out[-1]["reply"]
```

> [!NOTE]
> Look at what you didn't write: no verification, no masking, no logging and no outage handling. Being in `PERSONAL` and reading through `_read` brings all four.

To suggest the question on the website too, add it to `web/src/prompts.json` with its `intent`. `tests/test_prompts.py` then checks that all three phrasings are understood.

## Adding a lookup

If the data isn't available yet, add a method to `backend/mock_bank.py` and list it in `READ_TOOLS` in `backend/control.py` with the fields it returns:

```python
    "get_cheque_book": ("cheque_book", ["status", "dispatched_on"]),
```

Without that line the control layer refuses the request. That is the allow-list doing its job.

## Adding an action

Anything that changes something takes more steps, because each one is a safeguard:

1. Add the method to `backend/mock_bank.py`. It must return `ok` and a `reference`.
2. Add the name to `ACTION_TOOLS` in `backend/control.py`.
3. In `execute`, call the method **and** write the check that reads the result back. Without it Vaani could say "done" when it isn't.
4. In `backend/dialogue.py`, call `control.propose` and store the token in `s.pending` with `"kind": "confirm"`, as `_block` does.
5. Write the confirmation sentence so that it names the exact change.
6. Add tests for yes, no, a correction, an expired permission and an outage.

## Adding a language

Gujarati and Rajasthani were added this way. [`backend/gujarati.py`](../../backend/gujarati.py) is the template for a language with its own script, [`backend/rajasthani.py`](../../backend/rajasthani.py) for one that shares a script and is told apart by its words.

1. **Replies:** add the language's code to every entry in `backend/responses.py`. Missing entries fall back to English, so you can go step by step.
2. **Detection:** teach `detect_language` in `backend/nlu.py` to recognise it. A language with its own script is easiest.
3. **Understanding:** add patterns for the new words to `PATTERNS`, and to the yes, no, on and off expressions.
4. **Speech:** add its code to `ALL` in `web/src/voice.ts`, and its everyday words to `choose` in `backend/nlu.py`, so that she can tell it apart.
5. **Suggestions and tests:** add the phrases to `web/src/prompts.json`, and some you haven't tuned for to `benchmark/intent_eval.py`.

The control layer doesn't change for any of this.

## Before you hand it over

```bash
python -m pytest -q
python -m benchmark.run_benchmark
```

The benchmark stops with an error if any call ends wrongly, if an action runs without a yes, or if a sensitive number reaches the log.
