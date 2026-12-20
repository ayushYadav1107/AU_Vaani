"""Intent understanding: rules vs LLM vs hybrid, with confidence calibration.

    python -m benchmark.intent_eval          # rules only (offline)
    python -m benchmark.intent_eval --llm    # also LLM-only and hybrid (needs a key in .env; about 9 minutes on Groq's free plan)

Two utterance sets:
  * tuned:    the 29 labelled turns from benchmark/run_benchmark.py. The rules were written against these.
  * held-out: 42 paraphrases below, written and labelled before being run, and NOT used to tune the rules.
              The gap between the two is the honest measure of how well the rules generalise.

Modes:
  * rules:  nlu.parse only (what every other benchmark number uses)
  * llm:    llm.classify on every utterance (no rules)
  * hybrid: what Vaani runs: rules first, LLM only when the rules say "unknown" (llm.fallback)

Calibration: does a stated confidence of 0.9 mean right 9 times in 10? Reported per confidence bin with the
expected calibration error (ECE). "Confident and wrong" (>= 0.7) are the turns that matter most: Vaani acts
on them without asking again (any bank action still needs verification and an explicit yes).
"""
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")  # the summary has symbols that Windows' default encoding can't print

from backend import llm, nlu  # noqa: E402
from benchmark.run_benchmark import S  # noqa: E402

# (utterance, language, gold intent). Frozen: add new lines, never edit to make a mode pass.
HELD_OUT = [
    ("How much money is left in my savings?", "en", "balance"),
    ("Can you check what I've got in my account right now", "en", "balance"),
    ("When is my deposit going to mature", "en", "fd"),
    ("What's the payout on my fixed deposit at maturity", "en", "fd"),
    ("How much is my next loan installment", "en", "loan_emi"),
    ("My card got stolen at the station, please freeze it", "en", "card_block"),
    ("Stop my debit card from working at shops", "en", "card_controls"),
    ("Show me where my money went this week", "en", "txn_history"),
    ("What do I owe on my credit card", "en", "credit_card"),
    ("Someone took 5000 from my account without asking me", "en", "dispute"),
    ("Let me speak to someone from the bank", "en", "human_agent"),
    ("What's needed to open a joint account", "en", "kb"),
    ("Which savings account doesn't need a minimum balance", "en", "kb"),
    ("Is there any fee for an extra cheque book", "en", "kb"),
    ("Will it rain tomorrow in Jaipur", "en", "unknown"),
    ("Mere khaate mein kitna paisa bacha hai", "hinglish", "balance"),
    ("Account mein kitne rupaye hain abhi", "hinglish", "balance"),
    ("Meri FD kab khatam hogi", "hinglish", "fd"),
    ("Loan ki agli kisht kitni hai", "hinglish", "loan_emi"),
    ("Card chori ho gaya, turant band karo", "hinglish", "card_block"),
    ("Online payment wala option band kar do card pe", "hinglish", "card_controls"),
    ("Kal kya kya kharcha hua mera dikhao", "hinglish", "txn_history"),
    ("Credit card ka kitna dena baaki hai", "hinglish", "credit_card"),
    ("Mere account se paise nikal gaye, maine kuch nahi kiya", "hinglish", "dispute"),
    ("Mujhe kisi banda se baat karwao", "hinglish", "human_agent"),
    ("Senior citizen ko FD pe kitna byaj milta hai", "hinglish", "kb"),
    ("Naya account kholne ke liye kya kya lagega", "hinglish", "kb"),
    ("Gold loan kaise milta hai", "hinglish", "kb"),
    ("Aaj match kaun jeetega", "hinglish", "unknown"),
    ("Mera saara hisaab kitaab batao", "hinglish", "summary"),
    ("मेरे खाते में कितने रुपये बचे हैं", "hi", "balance"),
    ("मेरी सावधि जमा कब पूरी होगी", "hi", "fd"),
    ("अगली किस्त कितने की है", "hi", "loan_emi"),
    ("मेरा कार्ड गुम हो गया है उसे बंद कीजिए", "hi", "card_block"),
    ("एटीएम से पैसे निकालना बंद कर दो", "hi", "card_controls"),
    ("पिछले हफ्ते के लेनदेन दिखाइए", "hi", "txn_history"),
    ("क्रेडिट कार्ड का कितना भुगतान बाकी है", "hi", "credit_card"),
    ("मेरे खाते से बिना बताए पैसे कट गए", "hi", "dispute"),
    ("किसी अधिकारी से बात कराइए", "hi", "human_agent"),
    ("बचत खाता खोलने के लिए कौन से कागज़ चाहिए", "hi", "kb"),
    ("होम लोन की ब्याज दर क्या है", "hi", "kb"),
    ("आज मौसम कैसा रहेगा", "hi", "unknown"),
]
# The first rules-only run on the held-out set, before anything was changed. Kept because it is the honest
# generalisation figure: the one confident error it found (a fraud report heard as "goodbye") was then fixed,
# so held-out numbers from later runs are slightly optimistic for that line.
FIRST_RUN = ("**First held-out run (2026-12-19, before any fix): rules 74% (31/42), 10 abstained, 1 confident & wrong** "
             "(\"Mere account se paise nikal gaye, maine kuch nahi kiya\" → goodbye). That line then drove a fix and a "
             "regression call in the benchmark, so later held-out figures are slightly optimistic for it.")
BINS = [(0.0, 0.5), (0.5, 0.7), (0.7, 0.85), (0.85, 1.01)]


# Gujarati was added later. Same rule: written and labelled before the first run, never used to tune the rules.
HELD_OUT_GU = [
    ("મારા ખાતામાં કેટલા પૈસા બચ્યા છે", "gu", "balance"),
    ("ખાતામાં અત્યારે કેટલી રકમ છે", "gu", "balance"),
    ("મારી ફિક્સ્ડ ડિપોઝિટ ક્યારે પૂરી થાય છે", "gu", "fd"),
    ("લોનનો આગલો હપ્તો કેટલો છે", "gu", "loan_emi"),
    ("ક્રેડિટ કાર્ડ પર કેટલું ભરવાનું છે", "gu", "credit_card"),
    ("ગઈકાલે ક્યાં ક્યાં ખર્ચ થયો તે બતાવો", "gu", "txn_history"),
    ("મારું કાર્ડ ચોરાઈ ગયું છે, તરત બંધ કરો", "gu", "card_block"),
    ("કાર્ડથી ઓનલાઈન ખરીદી બંધ કરી દો", "gu", "card_controls"),
    ("કોઈએ મારી જાણ વગર મારા ખાતામાંથી પૈસા કાઢ્યા છે", "gu", "dispute"),
    ("મને બેંકના માણસ જોડે વાત કરાવો", "gu", "human_agent"),
    ("નવું ખાતું ખોલાવવા શું શું લાવવું પડે", "gu", "kb"),
    ("હેલ્થ વીમો મળે છે તમારી પાસે", "gu", "kb"),
    ("એક વર્ષની એફડી પર કેટલું વ્યાજ મળે", "gu", "kb"),
    ("આજે ક્રિકેટ મેચ કોણ જીત્યું", "gu", "unknown"),
]

# Rajasthani was added on 2026-12-20. Same rule again. Some are in Roman letters, because people type it that way.
HELD_OUT_RAJ = [
    ("म्हारै खाता में कित्ता रिपिया बच्या है", "raj", "balance"),
    ("म्हनै बतावो खाता में कित्तो पईसो पड़्यो है", "raj", "balance"),
    ("म्हारी एफडी कद पूरी होसी", "raj", "fd"),
    ("लोन री अगली किस्त कित्ती है", "raj", "loan_emi"),
    ("क्रेडिट कार्ड रो कित्तो भरणो है", "raj", "credit_card"),
    ("काल कठै कठै खरचो होयो बतावो", "raj", "txn_history"),
    ("म्हारो कार्ड कोई चोर लेग्यो, फटाफट बंद करो", "raj", "card_block"),
    ("कार्ड सूं ऑनलाइन खरीदारी बंद करद्यो", "raj", "card_controls"),
    ("म्हारै खाता सूं बिना बताये पईसा काट लिया", "raj", "dispute"),
    ("म्हनै बैंक रै किणी आदमी सूं बात करणी है", "raj", "human_agent"),
    ("नयो खातो खोलण सारू कांई कांई लागसी", "raj", "kb"),
    ("एक साल री एफडी माथै कित्तो ब्याज मिलसी", "raj", "kb"),
    ("mharo card gum hogyo, band kar dyo", "raj", "card_block"),
    ("आज जैपर में मौसम कैड़ो रैसी", "raj", "unknown"),
]


def tuned_set():
    """Labelled turns from the scripted calls, with the previous labelled intent as conversational context."""
    out = []
    for _sid, lang, _j, _ci, steps, _exp, _act in S:
        if lang in ("gu", "raj") or _j == "phone_habits":  # reported on its own, so the older figures stay comparable
            continue
        last = None
        for step in steps:
            if step[0] == "say" and step[2]:
                out.append((step[1], lang, step[2], last))
                last = step[2]
    return out


_answers, _last, _adjust = {}, [0.0], [0.0]
_ask = llm.classify


def classify_once(text, last_topic=None):
    """One request per sentence, shared by the LLM and hybrid modes. On Groq at most 10 a minute, the free limit."""
    key = (text, last_topic)
    if key in _answers:
        _adjust[0] += _answers[key][1]  # count the time the request really took
    else:
        t0 = time.perf_counter()
        if llm.config.LLM_PROVIDER == "groq":
            time.sleep(max(0.0, _last[0] + 6.2 - time.monotonic()))
            _last[0] = time.monotonic()
        t1 = time.perf_counter()
        _adjust[0] -= t1 - t0  # the wait is ours, not the model's
        answer = _ask(text, last_topic)
        _answers[key] = answer, time.perf_counter() - t1
    return _answers[key][0]


def predict(mode, text, last_topic):
    if mode == "llm":
        g = classify_once(text, last_topic)
        return (g["intent"], float(g.get("confidence", 0))) if g else ("unknown", 0.0)
    r = nlu.parse(text, "hinglish", last_topic)
    if mode == "hybrid" and r.intent == "unknown":
        return llm.fallback(text, last_topic) or (r.intent, r.confidence)
    return r.intent, r.confidence


def evaluate(mode, items):
    rows = []
    for text, lang, gold, last in items:
        _adjust[0], t0 = 0.0, time.perf_counter()
        intent, conf = predict(mode, text, last)
        rows.append({"text": text, "lang": lang, "gold": gold, "pred": intent, "conf": round(conf, 2),
                     "ok": intent == gold, "ms": round((time.perf_counter() - t0 + _adjust[0]) * 1000, 1)})
    return rows


def summarise(rows):
    by_lang = defaultdict(lambda: [0, 0])
    for r in rows:
        by_lang[r["lang"]][0] += r["ok"]
        by_lang[r["lang"]][1] += 1
    bins, ece = [], 0.0
    for lo, hi in BINS:
        b = [r for r in rows if lo <= r["conf"] < hi]
        if b:
            acc = sum(r["ok"] for r in b) / len(b)
            conf = sum(r["conf"] for r in b) / len(b)
            ece += len(b) / len(rows) * abs(acc - conf)
            bins.append({"bin": f"{lo:.2f}–{min(hi, 1):.2f}", "n": len(b), "mean_conf": round(conf, 2), "accuracy": round(acc, 2)})
    ms = sorted(r["ms"] for r in rows)
    return {"n": len(rows), "accuracy": round(sum(r["ok"] for r in rows) / len(rows), 3),
            "by_language": {k: f"{v[0]}/{v[1]}" for k, v in by_lang.items()},
            "abstained": sum(r["pred"] == "unknown" and r["gold"] != "unknown" for r in rows),
            "confident_wrong": sum(not r["ok"] and r["pred"] != "unknown" and r["conf"] >= 0.7 for r in rows),
            "ece": round(ece, 3), "calibration": bins, "p50_ms": ms[len(ms) // 2]}


def run(use_llm=False):
    modes = ["rules"]
    if use_llm:
        llm.classify = classify_once  # llm.fallback, used by the hybrid mode, then shares the answers
        if not llm.available():
            sys.exit("--llm needs LLM_PROVIDER set (and AWS SSO login or an API key). See README > Optional LLM.")
        modes += ["llm", "hybrid"]
    sets = {"tuned": tuned_set(), "held_out": [(t, lang, g, None) for t, lang, g in HELD_OUT],
            "held_out_gujarati": [(t, lang, g, None) for t, lang, g in HELD_OUT_GU],
            "held_out_rajasthani": [(t, lang, g, None) for t, lang, g in HELD_OUT_RAJ]}
    results = {m: {name: evaluate(m, items) for name, items in sets.items()} for m in modes}
    summary = {m: {name: summarise(rows) for name, rows in v.items()} for m, v in results.items()}
    if use_llm:
        summary["llm_usage"] = dict(llm.USAGE)

    md = ["# Intent understanding: rules vs LLM vs hybrid", "",
          f"Run: {time.strftime('%Y-%m-%d %H:%M')} · modes: {', '.join(modes)}"
          + (f" · model: {llm.model()}" if use_llm else
             " · LLM modes not run (needs `--llm` and model access)"), "",
          "*Tuned* = turns the rules were written against. *Held-out* = paraphrases written and labelled before being run, "
          "never used to tune the rules. *Abstained* = said \"unknown\" so Vaani asks again (safe). "
          "*Confident & wrong* = confidence ≥ 0.7 on the wrong intent (Vaani proceeds; bank actions still need verification and a yes).", "",
          FIRST_RUN, "",
          "| Mode | Set | Accuracy | English | Hindi | Hinglish | Gujarati | Rajasthani | Abstained | Confident & wrong | ECE | p50 ms |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in modes:
        for name in sets:
            x = summary[m][name]
            md.append(f"| {m} | {name.replace('_', '-')} | **{round(100 * x['accuracy'])}%** ({round(x['accuracy'] * x['n'])}/{x['n']}) | "
                      f"{x['by_language'].get('en', '–')} | {x['by_language'].get('hi', '–')} | {x['by_language'].get('hinglish', '–')} | {x['by_language'].get('gu', '–')} | {x['by_language'].get('raj', '–')} | "
                      f"{x['abstained']} | {x['confident_wrong']} | {x['ece']} | {x['p50_ms']} |")
    md += ["", "## Calibration (tuned + held-out)", "", "Does the stated confidence match how often the intent is right?", "",
           "| Mode | Confidence bin | Turns | Mean confidence | Actual accuracy |", "|---|---|---|---|---|"]
    for m in modes:
        cal = summarise(results[m]["tuned"] + results[m]["held_out"])
        summary[m]["combined_calibration"] = cal
        md += [f"| {m} | {b['bin']} | {b['n']} | {b['mean_conf']} | {b['accuracy']} |" for b in cal["calibration"]]
        md.append(f"| {m} | **ECE** | {cal['n']} | | **{cal['ece']}** |")
    if use_llm:
        u = llm.USAGE
        md += ["", f"LLM usage for this run: {u['calls']} calls, {u['input_tokens']} input / {u['output_tokens']} output tokens."]
    md += ["", "## Held-out turns", "", "| Utterance | Lang | Gold | " + " | ".join(modes) + " |", "|---|---|---|" + "---|" * len(modes)]
    for name, i, (text, lang, gold, _) in [(n, i, t) for n in ("held_out", "held_out_gujarati", "held_out_rajasthani") for i, t in enumerate(sets[n])]:
        cells = []
        for m in modes:
            r = results[m][name][i]
            cells.append(f"{'✅' if r['ok'] else '❌'} {r['pred']} ({r['conf']})")
        md.append(f"| {text} | {lang} | {gold} | " + " | ".join(cells) + " |")

    out = ROOT / "benchmark"
    (out / "intent_eval.json").write_text(json.dumps({"summary": summary, "results": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "intent_eval.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:10 + 4 * len(modes)]))
    return summary


if __name__ == "__main__":
    run("--llm" in sys.argv)
