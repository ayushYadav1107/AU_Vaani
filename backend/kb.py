"""Knowledge-base retrieval (BM25) over the files in kb/.

Reads .md / .txt always, .pdf if `pypdf` is installed and .docx if `python-docx` is installed,
so you can drop the organisers' KB files (CASA + TD, Assets, MF/HI/LI, Rates at a Glance) straight in.

A section may carry ready-to-speak lines, which Vaani prefers over reading raw text aloud:
    > en: ...
    > hinglish: ...
    > hi: ...
    > gu: ...
    > raj: ...
Rates come from kb/rates.csv (product, variant, rate_pct_pa, over_months, up_to_months, source).
"""
import csv
import math
import re
from collections import Counter
from dataclasses import dataclass, field

from .config import KB_DIR
from .gujarati import SYNONYMS as GUJARATI
from .nlu import NUMWORD
from .rajasthani import SYNONYMS as RAJASTHANI

STOP = {"the", "a", "an", "is", "are", "of", "to", "for", "and", "or", "in", "on", "with", "what", "which", "how", "do",
        "does", "can", "i", "me", "my", "you", "your", "it", "this", "that", "be", "kya", "hai", "hain", "ka", "ki", "ke",
        "ko", "se", "mein", "me", "mujhe", "mera", "meri", "batao", "bataiye", "please", "wala", "wali", "kaunsa", "konsa",
        "kaun", "sa", "chahiye", "about", "tell", "want", "need", "hota", "kaise", "aur", "bhi", "koi", "kuch"}
SYNONYMS = {
    "zero": ["zero", "minimum", "bsbda", "basic"], "जीरो": ["zero", "minimum", "bsbda"], "ज़ीरो": ["zero", "minimum", "bsbda"],
    "lounge": ["lounge", "airport"], "लाउंज": ["lounge", "airport"], "byaj": ["interest", "rate"], "byaaj": ["interest", "rate"],
    "ब्याज": ["interest", "rate"], "documents": ["documents", "kyc"], "dastavez": ["documents", "kyc"], "kagaz": ["documents", "kyc"],
    "दस्तावेज": ["documents", "kyc"], "दस्तावेज़": ["documents", "kyc"], "khol": ["open", "opening"], "kholna": ["open", "opening"],
    "kholne": ["open", "opening"], "खोल": ["open", "opening"], "खाता": ["account", "savings"], "अकाउंट": ["account", "savings"],
    "कार्ड": ["card"], "fd": ["fixed", "deposit", "fd"], "एफडी": ["fixed", "deposit", "fd"], "बीमा": ["insurance"],
    "loan": ["loan"], "लोन": ["loan"], "emi": ["emi", "loan"], "kisht": ["emi", "loan"], "charges": ["charges", "fees"],
    "fees": ["fees", "charges"], "savings": ["savings", "account"], "bachat": ["savings", "account"], "premature": ["premature", "withdrawal"],
    "atm": ["atm", "card", "controls"], "online": ["online", "ecommerce", "controls"], "eligibility": ["eligibility", "eligible"],
    "eligible": ["eligibility", "eligible"], "sip": ["sip", "mutual", "fund"], "insurance": ["insurance"],
}
SYNONYMS.update(GUJARATI)
SYNONYMS.update(RAJASTHANI)
YEAR = re.compile(r"y(ea)?r|saal|sal|baras|साल|वर्ष|बरस|વર્ષ")
TENURE = re.compile(r"(?<!\S)(\d+(?:\.\d+)?|" + "|".join(sorted(NUMWORD, key=len, reverse=True)) + r")\s*(years?|yrs?|saal|sal|baras|months?|mahin[aeo]|साल|वर्ष|बरस|महीन\S*|વર્ષ\S*|મહિન\S*)")
NOT_OURS = re.compile(r"crypto|bitcoin|क्रिप्टो|ક્રિપ્ટો|बिटकॉइन|\bnft\b", re.I)
SENIOR = re.compile(r"senior|bujurg|वरिष्ठ|सीनियर|बुज़ुर्ग|બુઝુર્ગ|વરિષ્ઠ|સિનિયર")
TOKEN = re.compile(r"[a-z0-9]+|[ऀ-ॿ]+|[઀-૿]+")


def tokens(text):
    out = []
    for t in TOKEN.findall(text.lower()):
        if t in STOP:
            continue
        out.extend(SYNONYMS.get(t, [t]))
    return out


@dataclass
class Chunk:
    source: str
    heading: str
    text: str
    spoken: dict = field(default_factory=dict)
    keywords: str = ""


class KnowledgeBase:
    def __init__(self, folder=KB_DIR):
        self.folder = folder
        self.reload()

    def reload(self):
        self.chunks, self.rates, self.rates_file = [], [], None
        for p in sorted(self.folder.glob("*")):
            suffix = p.suffix.lower()
            try:
                if suffix in (".md", ".txt"):
                    self._add_markdown(p.name, p.read_text(encoding="utf-8"))
                elif suffix == ".pdf":
                    self._add_plain(p.name, self._read_pdf(p))
                elif suffix == ".docx":
                    self._add_plain(p.name, self._read_docx(p))
                elif suffix == ".csv" and "rate" in p.name.lower():
                    with p.open(encoding="utf-8") as f:
                        self.rates.extend(csv.DictReader(f))
                    self.rates_file = p.name
            except Exception as exc:  # a broken file shouldn't take the agent down
                print(f"[kb] skipped {p.name}: {exc}")
        self._index()

    @staticmethod
    def _read_pdf(p):
        from pypdf import PdfReader  # optional dependency
        return "\n\n".join(page.extract_text() or "" for page in PdfReader(str(p)).pages)

    @staticmethod
    def _read_docx(p):
        import docx  # python-docx, optional dependency
        return "\n\n".join(par.text for par in docx.Document(str(p)).paragraphs)

    def _add_markdown(self, name, text):
        if name.lower() == "readme.md":
            return
        parts = re.split(r"^##\s+", text, flags=re.M)
        for part in parts[1:]:
            heading, _, body = part.partition("\n")
            spoken, keywords, lines = {}, "", []
            for line in body.splitlines():
                m = re.match(r"^>\s*(en|hinglish|hi|gu|raj):\s*(.+)$", line.strip())
                if m:
                    spoken[m.group(1)] = m.group(2).strip()
                elif line.lower().startswith("keywords:"):
                    keywords = line.split(":", 1)[1]
                else:
                    lines.append(line)
            self.chunks.append(Chunk(name, heading.strip(), "\n".join(lines).strip(), spoken, keywords))

    def _add_plain(self, name, text):
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        buf, head = [], None
        for p in paras:
            if head is None:
                head = p.split("\n")[0][:80]
            buf.append(p)
            if sum(len(b) for b in buf) > 700:
                self.chunks.append(Chunk(name, head, "\n".join(buf)))
                buf, head = [], None
        if buf:
            self.chunks.append(Chunk(name, head or name, "\n".join(buf)))

    def _index(self):
        self.docs = [tokens(f"{c.heading} {c.heading} {c.keywords} {c.keywords} {c.text}") for c in self.chunks]
        self.avgdl = sum(len(d) for d in self.docs) / max(1, len(self.docs))
        df = Counter()
        for d in self.docs:
            df.update(set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.tf = [Counter(d) for d in self.docs]

    def search(self, query, k=3, k1=1.4, b=0.75):
        if NOT_OURS.search(query):  # words like "trading" or "penalty" would still match something
            return []
        q = tokens(query)
        scores = []
        for i, tf in enumerate(self.tf):
            dl = len(self.docs[i])
            s = sum(self.idf.get(t, 0) * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * dl / self.avgdl)) for t in q if t in tf)
            scores.append((s, i))
        scores.sort(reverse=True)
        return [(round(s, 2), self.chunks[i]) for s, i in scores[:k] if s > 0]

    def find_rates(self, query):
        """Rows of the rate sheet for this question. With a length of time ("1 year", "18 mahine"), the row it falls into.
        Without one, the highest rate on offer. For deposits the senior citizen rate comes along."""
        q = set(tokens(query))
        hits = []
        for row in self.rates:
            words = set(tokens(f"{row.get('product', '')} {row.get('variant', '')}"))
            overlap = len(q & words)
            if overlap:
                hits.append((overlap, row))
        hits.sort(key=lambda h: -h[0])
        best = hits[0][0] if hits else 0
        rows = [row for o, row in hits if o == best]
        if rows and rows[0].get("up_to_months"):
            senior = [r for r in self.rates if "senior" in r["product"].lower()]
            rows = [r for r in self.rates if r["product"] == "Fixed deposit"]
            m = TENURE.search(query)
            if m:
                n = float(m.group(1)) if m.group(1)[0].isdigit() else NUMWORD[m.group(1)]
                months = n * (12 if YEAR.match(m.group(2)) else 1)
                pick = lambda rs: [r for r in rs if float(r["over_months"]) < months <= float(r["up_to_months"])]  # noqa: E731
            else:
                pick = lambda rs: [max(rs, key=lambda r: float(r["rate_pct_pa"]))]  # noqa: E731
            return pick(senior) if SENIOR.search(query) else pick(rows) + pick(senior)
        return rows[:3]
