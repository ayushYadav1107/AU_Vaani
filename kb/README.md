# Knowledge base

The files here are **sample content written for the prototype**, not AU Bank's real product information.
Replace or add to them with the knowledge-base files the organisers provided:

- CASA + TD KB (savings accounts and term deposits)
- Assets KB (loans)
- MF, HI, LI and 3-in-1 KB (mutual funds, health and life insurance, 3-in-1 account)
- Rates at a Glance (effective 23 April 2026)

Vaani reads `.md` and `.txt` files directly. It also reads `.pdf` (install `pypdf`) and `.docx`
(install `python-docx`), so you can drop the provided files straight into this folder.

## Writing sections Vaani can speak well

In a `.md` file, each `## Heading` is one section. Optional lines make answers sound natural on a call:

```
## Zero balance savings account
keywords: zero balance, no minimum balance, basic savings
> en: One short spoken answer in English.
> hinglish: Wahi jawab Hinglish mein.
> hi: वही जवाब हिंदी में।
Longer reference text, used for search and shown on screen.
```

## Rates

Put rates in `rates.csv` with columns `product, variant, rate_pct_pa, source`.
The sample rows are marked `ILLUSTRATIVE`, and Vaani says so out loud when it reads one.
Copy the real figures from the Rates at a Glance sheet and change `source` to e.g. `Rates at a Glance, 23 Apr 2026`.
