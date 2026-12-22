"""Things people say on every phone call: again, slower, another language, one minute."""
import pytest

from backend import nlu

from .test_journeys import call, env, kinds  # noqa: F401  (env is a fixture)


@pytest.mark.parametrize("text, intent", [
    ("Sorry, can you say that again?", "repeat"), ("I didn't catch that", "repeat"), ("Samajh nahi aaya, phir se boliye", "repeat"), ("दोबारा बोलिए", "repeat"), ("ફરીથી કહો", "repeat"), ("पाछो बोलो", "repeat"),
    ("You're speaking too fast", "slower"), ("thoda dheere bolo", "slower"), ("धीरे बोलिए", "slower"), ("ધીમે બોલો", "slower"), ("aap bahut tez bol rahi ho", "slower"), ("speak faster", "faster"),
    ("one minute please", "hold"), ("ek minute rukiye", "hold"), ("speak in english", "language"), ("Hindi mein baat karo", "language"), ("ગુજરાતીમાં બોલો", "language"), ("राजस्थानी में बात करो", "language"),
    ("say my balance again", "balance"), ("block my card, jaldi", "card_block"), ("I want to talk to a human agent", "human_agent"), ("Galat debit hua hai, dobara nahi chahiye", "dispute")])
def test_heard_as(text, intent):
    assert nlu.parse(text, "en").intent == intent


def test_again_and_slower_never_count_as_a_yes(env):  # noqa: F811
    engine, bank, caller = env
    cid, out = call(engine, caller, "Block my debit card permanently", "#CIF")
    question = out[-1]["reply"].split("verified. ")[-1]
    for said in ("ok, say that again", "yes yes, slower please", "ok one minute", "okay, in Hindi please"):
        out.append(engine.handle_text(cid, said))
        assert out[-1]["state"]["pending"] == "confirm" and not kinds(out, "action"), said
        if said.startswith("ok, say"):
            assert question in out[-1]["reply"]
    for said, part in (("yes, are you a human?", "not a person"), ("yes, transfer 5000 rupees to Rahul", "can't send money")):
        cid2, more = call(engine, caller, "Block my debit card permanently", "#CIF", said)
        assert part in more[-1]["reply"] and "Shall I go ahead?" in more[-1]["reply"] and more[-1]["state"]["pending"] == "confirm" and not kinds(more, "action")
    assert "ब्लॉक होगा" in out[-1]["reply"] and out[-1]["lang"] == "hi" and out[-1]["state"]["pace"] < 1
    assert bank._customers[engine.sessions[cid].cif]["debit_card"]["status"] == "Active"
    out.append(engine.handle_text(cid, "yes"))
    assert out[-1]["lang"] == "hi" and kinds(out, "action", "ok")  # the language stays as asked, and a real yes still works


def test_an_answer_is_repeated_in_the_language_asked_for(env):  # noqa: F811
    engine, _, caller = env
    cid, out = call(engine, caller, "When does my FD mature?", "#CIF", "Gujarati please")
    assert out[-1]["lang"] == "gu" and "એફડી" in out[-1]["reply"]
    assert engine.sessions[cid].done == ["Shared FD details"]  # said twice, done once
    assert "Tamil" not in engine.handle_text(cid, "Can you speak Tamil?")["reply"] and engine.sessions[cid].lang == "gu"
    assert engine.handle_text(cid, "I don't know Gujarati")["lang"] == "en"


def test_digits_are_asked_for_again_while_waiting_for_the_keypad(env):  # noqa: F811
    engine, _, caller = env
    for intent, said in {"identity": ["Are you a human?", "Aap insaan ho ya machine?", "क्या आप इंसान हैं?", "તમે માણસ છો?", "थे मिनख हो के?", "Who made you?"],
                         "payment": ["Transfer 5000 rupees to Rahul", "Rahul ko 5000 rupaye bhejo", "राहुल को 5000 रुपये भेजो", "पैसे ट्रांसफर करने हैं", "રાહુલને 5000 રૂપિયા મોકલો", "राहुल नै 5000 रिपिया भेज द्यो"],
                         "human_agent": ["I want to talk to a human", "Are you a robot? I want a human", "मुझे इंसान से बात करनी है", "માણસ સાથે વાત કરવી છે"],
                         "card_controls": ["Enable online transactions on my debit card. I need to make a payment now."],
                         "txn_history": ["I transferred 5000 rupees to Rahul, was it debited?"]}.items():
        assert [t for t in said if nlu.parse(t, "en").intent != intent] == []
    _, out = call(engine, caller, "Transfer 5000 rupees to Rahul", "yes")
    assert kinds(out, "control", "blocked") and out[-1]["transfer"] and not kinds(out, "tool")
    _, out = call(engine, caller, "What's my balance?", "what did you say?", "अंग्रेज़ी नहीं, हिंदी में बोलिए")
    assert "last 4 digits" in out[-2]["reply"] and "आख़िरी 4 अंक" in out[-1]["reply"] and out[-1]["state"]["auth_step"] == "cif"


def test_rajasthani_call_from_hello_to_done(env):  # noqa: F811
    engine, _, caller = env
    _, out = call(engine, caller, "खम्मा घणी", "म्हारो डेबिट कार्ड गमग्यो, ब्लॉक करद्यो", "#CIF", "हमेसा सारू", "हाँ, करद्यो")
    assert {r["lang"] for r in out[1:]} == {"raj"} and "होयग्यो" in out[-1]["reply"] and kinds(out, "action", "ok")


def test_a_forgotten_customer_id_is_never_read_out(env):  # noqa: F811
    engine, _, caller = env
    _, out = call(engine, caller, "What's my balance?", "I forgot my customer ID, what is it?", "मुझे कस्टमर आईडी याद नहीं है")
    assert len(kinds(out, "control", "blocked")) == 2 and all(caller["cif_last4"] not in r["reply"] for r in out)
    assert out[-1]["state"]["auth_step"] == "cif" and "एजेंट" in out[-1]["reply"]
    assert engine.handle_text(out[0]["call_id"], "एजेंट")["transfer"]
