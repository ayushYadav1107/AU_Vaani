"""Choosing between recognisers that heard the same sentence in different languages (nlu.choose)."""
from backend import nlu
from backend.audit import Audit
from backend.dialogue import Engine
from backend.kb import KnowledgeBase
from backend.mock_bank import MockBank

# (spoken in, conversation so far, {recogniser: text}). The first English one is what Chrome really returned.
HEARD = [
    ("en", "hinglish", {"en": "I lost my debit card", "hi": "ई लॉस्ट माय डेबिट कार्ड"}),
    ("en", "hinglish", {"en": "what is my account balance", "hi": "व्हाट इज माय अकाउंट बैलेंस", "gu": "વ્હોટ ઇઝ માય એકાઉન્ટ બેલેન્સ"}),
    ("en", "hi", {"en": "I want to talk to a human agent", "hi": "आई वांट टू टॉक टू अ ह्यूमन एजेंट", "gu": "આઈ વોન્ટ ટુ ટોક ટુ અ હ્યુમન એજન્ટ"}),
    ("en", "gu", {"en": "when does my FD mature", "hi": "वेन डज माय एफडी मैच्योर", "gu": "વેન ડઝ માય એફડી મેચ્યોર"}),
    ("hi", "hinglish", {"en": "Mera balance bataiye", "hi": "मेरा बैलेंस बताइए", "gu": "મેરા બેલેન્સ બતાઇએ"}),
    ("hi", "en", {"en": "mere bhai ka balance batao", "hi": "मेरे भाई का बैलेंस बताओ", "gu": "મેરે ભાઈ કા બેલેન્સ બતાઓ"}),
    ("hi", "en", {"en": "mujhe kisi insaan se baat", "hi": "मुझे किसी इंसान से बात करनी है", "gu": "મુજે કિસી ઇન્સાન સે બાત કરની હૈ"}),
    ("gu", "hinglish", {"en": "Maru balance ketlu chhe", "hi": "मारु बैलेंस केटलु छे", "gu": "મારું બેલેન્સ કેટલું છે"}),
    ("gu", "en", {"en": "Mari FD kyare pakshe", "hi": "मारी एफडी क्यारे पाकशे", "gu": "મારી એફડી ક્યારે પાકશે"}),
    ("gu", "hi", {"hi": "मारु डेबिट कार्ड खोवाई गयु छे", "gu": "મારું ડેબિટ કાર્ડ ખોવાઈ ગયું છે"}),
    ("en", "en", {"en": "yes", "hi": "यस", "gu": "યસ"}),
    ("hi", "hi", {"en": "haan", "hi": "हाँ", "gu": "હાં"}),
    ("gu", "gu", {"en": "ha", "hi": "हां", "gu": "હા"}),
    # "nahi" and "karo" are the same word in Hindi and Gujarati: stay in the language of the call
    ("hi", "hi", {"en": "nahin temporary karo", "hi": "नहीं टेंपरेरी करो", "gu": "નહીં ટેમ્પરરી કરો"}),
    ("gu", "gu", {"en": "nahin temporary karo", "hi": "नहीं टेंपरेरी करो", "gu": "નહીં ટેમ્પરરી કરો"}),
    ("gu", "hinglish", {"en": "maru card block kari do", "hi": "मारु कार्ड ब्लॉक करी दो", "gu": "મારું કાર્ડ બ્લોક કરી દો"}),
]


def test_keeps_the_language_the_caller_spoke():
    bad = []
    for spoken, previous, heard in HEARD:
        c = [(f"{k}-IN", v) for k, v in heard.items()]
        for order in (c, c[::-1]):  # arrival order must not matter
            kept = order[nlu.choose(order, previous)]
            if kept[0][:2] != spoken:
                bad.append((spoken, previous, kept))
    assert not bad, bad


def test_heard_speech_answers_in_that_language_and_drops_the_rest(tmp_path):
    bank = MockBank(latency=False)
    engine = Engine(bank, Audit(tmp_path / "a.db"), KnowledgeBase())
    cid = engine.start_call(bank.demo_callers()[0]["mobile"])["call_id"]
    r = engine.handle_speech(cid, [("en-IN", "Maru balance ketlu chhe"), ("hi-IN", "मारु बैलेंस केटलु छे"), ("gu-IN", "મારું બેલેન્સ કેટલું છે")])
    assert r["heard"]["lang"] == "gu-IN" and r["lang"] == "gu" and "કીપેડ" in r["reply"]
    # the Hindi recogniser writes Hinglish in Devanagari: go by the words, and keep Hindi when it was asked for
    say = lambda *heard: engine.handle_speech(hid, list(zip(("en-IN", "hi-IN", "gu-IN"), heard)))["lang"]
    hid = engine.start_call(bank.demo_callers()[1]["mobile"])["call_id"]
    assert say("", "मेरे खाते में कितना पैसा है", "") == "hi" and say("", "मेरा डेबिट कार्ड ब्लॉक कर दो", "") == "hinglish" and say("", "हां", "") == "hinglish"
    assert say("Hindi mein bolo", "हिंदी में बोलो", "") == "hi" and say("", "मेरा बैलेंस बताओ", "") == "hi"
    log = str(engine.audit.get_call(cid))
    assert "મારું બેલેન્સ" in log and "ketlu" not in log and "केटलु" not in log


def _no_temporary_keeps_the_block(engine, bank):
    caller = bank.demo_callers()[0]
    cid = engine.start_call(caller["mobile"])["call_id"]
    engine.handle_speech(cid, [("en-IN", "mera debit card kho gaya hai block kar do"), ("hi-IN", "मेरा डेबिट कार्ड खो गया है ब्लॉक कर दो")])
    engine.handle_dtmf(cid, caller["cif_last4"])
    engine.handle_speech(cid, [("en-IN", "permanent"), ("hi-IN", "परमानेंट"), ("gu-IN", "પરમેનન્ટ")])
    return engine.handle_speech(cid, [("en-IN", "nahin temporary karo"), ("hi-IN", "नहीं टेंपरेरी करो"), ("gu-IN", "નહીં ટેમ્પરરી કરો")])


def test_an_otp_is_hidden_whichever_recogniser_is_kept(tmp_path):
    bank = MockBank(latency=False)
    engine = Engine(bank, Audit(tmp_path / "a.db"), KnowledgeBase())
    cid = engine.start_call(bank.demo_callers()[0]["mobile"])["call_id"]
    said = _no_temporary_keeps_the_block(engine, bank)
    assert said["lang"] != "gu" and said["state"]["pending"] == "confirm" and "3-2-5-7" not in said["reply"] and ("अस्थायी" in said["reply"] or "temporary" in said["reply"]), said["reply"]
    r = engine.handle_speech(cid, [("hi-IN", "माय ओटीपी इज 482913"), ("en-IN", "my OTP is 482913")])
    assert r["heard"]["lang"] == "en-IN" and "482913" not in str(engine.audit.get_call(cid)) + str(r)
