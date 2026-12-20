"""Every suggestion the website offers must be understood the way its label says (web/src/prompts.json)."""
import json
from pathlib import Path

from backend import nlu

DATA = json.loads((Path(__file__).resolve().parent.parent / "web/src/prompts.json").read_text(encoding="utf-8"))


def test_suggested_questions_are_understood_in_every_language():
    bad = []
    for p in DATA["prompts"]:
        for lang, text in p["say"].items():
            r = nlu.parse(text, "hinglish" if lang != "en" else "en")
            ok = p["flag"] in r.flags if "flag" in p else r.intent == p["intent"]
            if not ok or r.lang != lang:
                bad.append((p["id"], lang, r.intent, sorted(r.flags), r.lang))
            if p["id"] == "bigtxns" and r.entities.get("find", {}).get("above") != 10000:
                bad.append((p["id"], lang, r.entities))
    assert not bad, bad


def test_suggested_replies_are_understood_in_every_language():
    checks = {"affirm": lambda r: r.affirm and not r.deny, "deny": lambda r: r.deny, "goodbye": lambda r: r.intent == "goodbye", "repeat": lambda r: r.intent == "repeat", "slower": lambda r: r.intent == "slower",
              "off": lambda r: bool(nlu.OFF.search(r.norm)), "on": lambda r: bool(nlu.ON.search(r.norm)) and not nlu.OFF.search(r.norm),
              "fd_amount": lambda r: (r.intent, r.sub) == ("fd", "amount")}
    bad = []
    for name, replies in DATA["replies"].items():
        for rep in replies:
            for lang in ("en", "hi", "hinglish", "gu", "raj"):
                r = nlu.parse(rep[lang], lang, "fd" if name == "fd_amount" else None)
                if not checks.get(rep["expect"], lambda r: rep["expect"] in r.entities)(r) or r.lang != lang:
                    bad.append((name, lang, rep[lang], r.intent, r.entities, r.lang))
    assert not bad, bad
