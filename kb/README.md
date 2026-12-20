# Knowledge base

[← Main README](../README.md) · [How answers are found](../docs/guide/knowledge-base.md) · [Customer data](../data/README.md)

The files Vaani may answer product questions from. If something isn't here, she says she doesn't know.

> [!IMPORTANT]
> The current files are **samples written for the prototype**, not AU Bank information. Replace them with the files the organisers provide.

```mermaid
flowchart LR
  q([Question]) --> s[Find the best section]
  s -->|good match| a[Answer, with the source]
  s -->|weak match| n[Say so,<br/>offer a person]
  r[rates.csv] --> s
  m[.md .txt .pdf .docx] --> s
```

## Put in the provided files

| File from the organisers | What to do |
|---|---|
| CASA + TD, Assets, MF, HI, LI and 3-in-1 | Drop the PDF or Word files into this folder |
| Rates at a Glance, effective 23 April 2026 | Copy the figures into `rates.csv` |

Then delete `sample_products.md`, so that sample answers don't compete with real ones, and restart the server. The suggested questions and some tests expect the sample content, so run `python -m pytest -q` and the [benchmark](../benchmark/README.md) afterwards and adjust what has changed.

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

`rates.csv` has the columns `product`, `variant`, `rate_pct_pa` and `source`. The sample rows are marked `ILLUSTRATIVE`, and she says so when she reads one. For real figures, change `source` to something like `Rates at a Glance, 23 Apr 2026`.
