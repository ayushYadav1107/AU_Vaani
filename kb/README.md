# Knowledge base

[← Main README](../README.md) · [How answers are found](../docs/guide/knowledge-base.md) · [Customer data](../data/README.md)

The files Vaani may answer product questions from. If something isn't here, she says she doesn't know.

> [!IMPORTANT]
> `au_products.md` was written from the knowledge base AU Bank provided for the hackathon: CASA and term deposits, assets, and mutual funds, insurance and 3-in-1. `rates.csv` holds the deposit rates of its *Rates at a Glance*, effective 23 April 2026. Each section names its source file. Where two provided files disagree, the section says so.

```mermaid
flowchart LR
  q([Question]) --> s[Find the best section]
  s -->|good match| a[Answer, with the source]
  s -->|weak match| n[Say so,<br/>offer a person]
  r[rates.csv] --> s
  m[.md .txt .pdf .docx] --> s
```

## Why not the original documents

PDF and Word files can be dropped into this folder and are searched as they are. But read aloud, a table of fees is hard to follow. So each topic became one short answer that a person can approve, in up to five languages, with the figures unchanged. The original files are not in this repository.

## Write sections she can speak well

PDF and Word files work as they are. Markdown gives better answers, because you can write the exact words:

```markdown
## Zero balance savings account
keywords: zero balance, no minimum balance, basic savings

> en: One short spoken answer in English.
> hinglish: Wahi jawab Hinglish mein.
> hi: वही जवाब हिंदी में।
> gu: એ જ જવાબ ગુજરાતીમાં.
> raj: बो ई जवाब राजस्थानी में।

Longer text, used for search and as a fallback.
```

- Each `##` heading is one section.
- `keywords` helps her find the section when callers use other words.
- The `>` lines are spoken word for word, so a person can approve them first.

## Rates

`rates.csv` has the columns `product`, `variant`, `rate_pct_pa`, `over_months`, `up_to_months` and `source`. Leave the two month columns empty for products without a length of time. A row whose `source` contains `ILLUSTRATIVE` is announced as an example.
