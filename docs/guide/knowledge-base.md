# The knowledge base

Product answers come from files in the `kb/` folder, never from the model's memory. If nothing in the files matches well enough, Vaani says she doesn't have that information and offers a person.

```mermaid
flowchart TD
  q([Product question]) --> rate{About a rate?}
  rate -->|yes| csv[Look up rates.csv]
  csv -->|row found| cite
  csv -->|no row| search
  rate -->|no| search[Search every section<br/>with BM25]
  search --> score{Best score<br/>2.0 or more?}
  score -->|no| none[Say she doesn't know,<br/>offer a person]
  score -->|yes| line{Ready-made line<br/>in this language?}
  line -->|yes| cite[Speak it and<br/>show the source]
  line -->|no, LLM set up| ground[LLM rephrases<br/>this passage only]
  line -->|no LLM| first[First sentences<br/>of the passage]
  ground --> cite
  first --> cite
```

Every answer carries a citation with the file, the section, how the words were produced and the match score. It appears under the reply on the call page and is kept in the audit log.

## Add your own content

Drop `.md`, `.txt`, `.pdf` or `.docx` files into `kb/`, then restart the server or call [reset the demo](api.md#reset-the-demo).

In Markdown files each `##` heading becomes one section:

```markdown
## Zero balance savings account
keywords: zero balance, no minimum balance, bsbda

> en: For a zero-balance account, the BSBDA needs no minimum balance.
> hinglish: Zero balance ke liye BSBDA sahi rahega.
> hi: ज़ीरो बैलेंस के लिए BSBDA सही रहेगा।

The full passage goes here. It is used for search and as a fallback.
```

- The `keywords` line helps search find the section when callers use other words.
- The `>` lines are spoken exactly as written. They give the best result, because a person has approved every word.

## Rates

`kb/rates.csv` holds the deposit rates of AU Bank's Rates at a Glance, effective 23 April 2026. Its columns are `product`, `variant`, `rate_pct_pa`, `over_months`, `up_to_months` and `source`. The two month columns decide which row answers "for 13 months". Vaani says the date with every rate, because the bank changes them.

> [!NOTE]
> The answers were written from the knowledge base AU Bank provided for the hackathon. The bank may have changed its products and rates since.
