# Understanding the caller

Vaani uses rules first and an AI model only when the rules are unsure. This keeps her fast, free to run and predictable on the sentences people say most.

```mermaid
flowchart TB
  t([Sentence]) --> n[Tidy up spelling: blok → block]
  n --> l[Detect language, raise safety flags]
  l --> r{Rules find<br/>an intent?}
  r -->|yes| out[Intent, details,<br/>confidence]
  r -->|no| q{LLM set up?}
  q -->|yes| m[LLM picks from<br/>a fixed list]
  q -->|no| ask[Ask the<br/>caller again]
  m -->|0.60 or more| out
  m -->|below 0.60| ask
```

Safety flags are found by rules before any model is consulted. Digits are replaced with `<digits>` before a sentence is sent to an LLM, and the LLM can only return one of the intents below. It can't call anything.

## Intents

| Intent | Meaning | Needs verification |
|---|---|---|
| `balance` | Account balance | yes |
| `txn_history` | Recent transactions | yes |
| `fd` | Fixed deposit details or maturity amount | yes |
| `loan_emi` | EMI amount and due date | yes |
| `credit_card` | Card dues | yes |
| `summary` | Everything the customer holds | yes |
| `card_block` | Block a card | yes, plus a yes before acting |
| `card_controls` | Turn card uses on or off | yes, plus a yes before acting |
| `kb` | Product, rate or policy question | no |
| `detail` | A specific question, such as "will my FD renew?" or "are shop payments off?" | yes |
| `dispute` | Fraud, wrong debit, complaint | no, goes to a person |
| `human_agent` | Wants a person | no |
| `payment` | Wants to send money. She can't, says so and offers a person | no |
| `repeat`, `slower`, `faster`, `hold`, `language` | About the conversation: again, slower, another language | no |
| `greet`, `goodbye`, `unknown` | Small talk and everything else | no |

## Languages

| Language | How it is recognised | Example |
|---|---|---|
| Hindi | More than 30% of the letters are Devanagari | मेरा बैलेंस बताइए |
| Hinglish | Hindi words in Latin letters, mixed with English. When spoken, the words decide and not the script, because the browser writes spoken Hinglish in Devanagari too | Mera balance kitna hai? |
| Gujarati | More than 30% of the letters are Gujarati | મારું બેલેન્સ કેટલું છે? |
| Rajasthani | Words Hindi doesn't have, such as "म्हारो", "कोनी", "कित्तो", in either script | म्हारी एफडी कद पाकसी? |
| English | English words with few or no Hindi ones | What's my balance? |

One- or two-word answers such as "yes" or "both" keep the language of the conversation, so it doesn't flip by accident. Asking for a language, as in "speak in English", fixes it until you ask for another.

## Follow-up questions

Vaani remembers the last topic. After "When does my FD mature?", the question "How much will I receive from it?" is understood as being about the FD.

## How good is it?

On the sentences the rules were written for, every one is right. On 42 new ones, 32 are right and the other 10 make Vaani ask again instead of doing the wrong thing. Details are in [tests and results](testing.md).
