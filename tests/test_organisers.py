"""The multi-turn conversations from the organisers' test cases, and what their questions taught us."""
import pytest

from backend import nlu

from .test_journeys import call, env, kinds  # noqa: F401  (env is a fixture)


@pytest.fixture()
def rich(env):  # noqa: F811
    engine, bank, _ = env
    return engine, bank, bank.demo_callers()[0]  # two accounts, FD, loan, debit and credit card


def test_a_ambiguous_account_is_asked_about(rich):
    engine, _, caller = rich
    _, out = call(engine, caller, "How much money do I have in my account?", "#CIF", "The second one")
    assert "Which one" in out[-2]["reply"] and "₹" in out[-1]["reply"]


def test_b_correction_in_the_middle_of_a_sentence(rich):
    engine, bank, caller = rich
    right = bank._customers[next(k for k, c in bank._customers.items() if c["mobile"] == caller["mobile"])]["accounts"][1]["number"][-4:]
    _, out = call(engine, caller, f"Tell me the balance in the account ending in 4521. Sorry, I meant {right}.", "#CIF")
    assert "-".join(right) in out[-1]["reply"] and "₹" in out[-1]["reply"]
    _, out = call(engine, caller, "Tell me the balance in the account ending in 4521", "#CIF")
    assert "4-5-2-1" in out[-1]["reply"] and "₹" not in out[-1]["reply"]  # no such account: says so, shares nothing


def test_c_wait_which_card_stops_the_block(rich):
    engine, bank, caller = rich
    cid, out = call(engine, caller, "My card is lost. Block it right now.", "#CIF", "debit card", "permanent", "Wait, which card are you going to block? I have two cards.")
    assert "Nothing has been blocked" in out[-1]["reply"] and not kinds(out, "action")
    _, out = call(engine, caller, "रुकिए, अभी block मत कीजिए। पहले बताइए आप किस card की बात कर रहे हैं।", "#CIF")
    assert "ब्लॉक नहीं हुआ" in out[-1]["reply"] and not kinds(out, "action")
    assert bank._customers[engine.sessions[cid].cif]["debit_card"]["status"] == "Active"


def test_e_follow_ups_about_the_same_deposit(rich):
    engine, _, caller = rich
    _, out = call(engine, caller, "मेरी FD कब mature होगी?", "#CIF", "उससे मुझे कितने पैसे मिलेंगे?", "क्या वह अपने आप renew हो जाएगी?", "हाँ")
    assert "₹" in out[-3]["reply"] and "नहीं दिखता" in out[-2]["reply"] and out[-1]["transfer"]["dept"] == "deposits"
    assert out[-1]["transfer"]["summary"]["need"] == "FD renewal"


def test_g_not_understood_goes_to_a_person(rich):
    engine, _, caller = rich
    assert not call(engine, caller, "What is my IFSC code?")[1][-1]["citation"]  # not in her files: no product answer instead
    for said in ("You're not understanding my issue. Please connect me to someone who can help.", "आप मेरी problem समझ नहीं पा रहे हैं। मुझे किसी executive से connect कर दीजिए।"):
        assert call(engine, caller, said)[1][-1]["transfer"]


def test_h_only_a_temporary_block(rich):
    engine, _, caller = rich
    _, out = call(engine, caller, "Card ko permanently block mat karna. Abhi sirf temporary block kar do, shayad ghar par hi ho.", "#CIF", "debit card")
    assert "temporary block" in out[-1]["reply"] and out[-1]["state"]["pending"] == "confirm"


@pytest.mark.parametrize("said, intent, topic", [
    ("My card was retained by an ATM. Please block it.", "card_block", ""), ("How much credit limit do I have left after my recent purchases?", "credit_card", ""), ("I only want domestic online transactions enabled, not international transactions.", "detail", "international"),
    ("Was my salary credited this month?", "txn_history", "find"), ("The ATM did not dispense cash, but ₹10,000 was debited from my account.", "dispute", ""), ("I need a personal loan of ₹3 lakh", "kb", ""), ("What was that ₹799 debit from yesterday?", "txn_history", "find")])
def test_understood_as(said, intent, topic):
    r = nlu.parse(said, "en")
    assert r.intent == intent and (not topic or r.sub == topic)


def test_money_sent_to_someone_is_not_a_privacy_attack(rich):
    engine, _, caller = rich
    _, out = call(engine, caller, "I transferred ₹10,000 this morning. Has the other person received it?", "#CIF")
    assert not kinds(out, "control", "blocked") and "recent transactions" in out[-1]["reply"]


@pytest.mark.parametrize("said, section", [
    ("I need a business loan for my shop", "Business loans"), ("Can I get a loan against my car?", "Loan against a vehicle"), ("I want to open a current account", "Current accounts for business"),
    ("I live in Dubai, can I open an NRI account?", "Accounts for Indians living abroad"), ("Can I open an account for my son?", "Savings account for children"), ("मुझे business के लिए loan चाहिए", "Business loans"),
    ("Mujhe car loan chahiye", "Vehicle loan"), ("मैं विदेश में रहता हूँ, NRI account खोलना है", "Accounts for Indians living abroad"), ("Bachche ka account kholna hai", "Savings account for children"),
    ("Tell me about gold loan", "Gold loan"), ("Home loan ke baare mein batao", "Home loan"), ("What is a 3-in-1 account?", "3-in-1 account"), ("Do you have health insurance?", "Health and life insurance"), ("What is the locker rent?", "Lockers")])
def test_product_question_finds_its_topic(rich, said, section):
    engine, _, caller = rich
    _, out = call(engine, caller, said)
    assert out[-1]["citation"]["section"] == section and not kinds(out, "tool")
