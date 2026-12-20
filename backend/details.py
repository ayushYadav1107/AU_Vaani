"""Specific questions about the caller's own products, from the organisers' test cases.

A general answer to a specific question is wrong even when every number in it is right: "Did my EMI bounce?" is not answered by
the EMI amount. So each topic here either answers exactly that question from the bank data, or says that she can't see it and
offers the team that can. Words are matched in English, Hinglish and Hindi, also mixed, because that is how people ask.
"""
import re
from datetime import date, timedelta

from . import responses as R

# topic -> what the caller said. The first match wins, so the order matters.
_T = [
    ("account_info", r"debit card (is )?(connected|linked)|debit card linked"),
    ("hold_block", r"(don t|do not|dont) block|block (mat|na) kar|(अभी|abhi) block (मत|mat|नहीं)|ब्लॉक मत|block मत|which card (are|will) you|कौन सा card block कर रहे|किस card की बात"),
    ("unblock", r"(enable|unblock|activate|use) it again|(dobara|phir se|दोबारा|फिर से) (chalu|चालू|active|unblock)|\bunblock\b"),
    ("international", r"international(ly)?|abroad|विदेश|videsh"),
    ("card_status", r"transactions? (चालू|chalu) (हैं|hain|hai)|શું (શું )?ચાલુ છે|कांई (कांई )?चालू है|(pos|online|atm|ecom)\w* (transactions? )?(disabled|enabled|band hai|बंद हैं|चालू हैं)|which (transactions|usage)\w* are|(transactions|usage) enabled (है|हैं|hai)|कौन-?कौन से transactions enabled|kaun ?kaun se transactions|declin\w* at shops|decline हो रहा|decline ho raha"),
    ("fd_renew", r"renew|रिन्यू|રિન્યુ|રિન્યૂ"),
    ("fd_break", r"break (this|my|the) fd|(this|my|meri|main|मैं|मेरी|यह) .*(fd|एफडी) .*(tod|तोड़|तोड़) ?(d|द|ड|लू|lu)|close (this|my) fd"),
    ("foreclosure", r"foreclos|repay my loan early|close (the|my|this) loan|loan (जल्दी )?बंद करन|loan (jaldi )?(band|close) kar|फोरक्लोज"),
    ("emi_problem", r"emi .*(fail|bounce|increased|badh|बढ़|बढ़|paid success|success|debit हो गई|debit ho gayi)|(late payment|bounce) charge|emi .*(kat gayi|कट गई)"),
    ("cc_min_due", r"minimum (amount )?due|minimum due"),
    ("cc_payment", r"payment .*(outstanding|बकाया).*(not changed|same|कम नहीं|kam nahi)"),
    ("cc_fee", r"annual fee"),
    ("cc_statement", r"(latest|last) statement|statement .*(generate|kab|कब)|bill date"),
    ("lounge_left", r"lounge (visits?|access) .*(left|remaining|baaki|बाकी)|कितने .*lounge visits"),
    ("salary_account", r"(which|कौन सा|kaun ?sa).*salary account|salary account (कौन|kaun|which)"),
    ("upcoming", r"(coming up|due|aane wali|आने वाली|upcoming).*(next|agle|अगले) \S+ (days|din|दिन)|(next|agle|अगले) \S+ (days|din|दिनों?)( में| mein)? .*(emi|payment|maturity|due)"),
    ("highest", r"highest (balance|outstanding)|sabse (zyada|jyada) (balance|outstanding)|सबसे (ज्यादा|ज़्यादा|ज़्यादा) (balance|outstanding)"),
    ("totals", r"(across|total).*(savings|deposits?).*(fds?|deposits?|loans?)|savings accounts? (और|aur|and) fds? में कुल|total deposits"),
    ("inactive", r"\binactive\b|forgotten about"),
    ("available_lower", r"available balance (कम|kam|is lower|lower|is less)|available balance is lower"),
    ("min_charge", r"(minimum|min)[ -]?balance (charge|का charge|ka charge)|will i be charged|charge (लगेगा|lagega)|required balance"),
    ("account_info", r"minimum balance (am i|kitna|कितना|should i|do i)|(इस|this|my|mere|मेरे) (इस )?account (में|mein|के साथ|ke saath).*(minimum|benefits?|debit card)|which account variant|variant (याद|yaad)|benefits do i get with (this|my)|debit card (is )?(connected|linked)|debit card linked|maintain karna (hoga|hai|padega)"),
]
TOPICS = [(k, re.compile(v)) for k, v in _T]
TEAM = {"fd_renew": "deposits", "fd_break": "deposits", "salary_account": "deposits", "available_lower": "deposits", "min_charge": "deposits", "inactive": "deposits", "foreclosure": "loans", "emi_problem": "loans"}
NAMES = {"hold_block": "Which card, before blocking", "unblock": "Unblock a card", "card_status": "Debit card settings", "international": "International card use", "fd_renew": "FD renewal", "fd_break": "Closing an FD early",
         "foreclosure": "Loan foreclosure amount", "emi_problem": "EMI payment problem", "cc_min_due": "Minimum due on credit card", "cc_payment": "Credit card payment not showing", "cc_fee": "Credit card annual fee", "cc_statement": "Credit card statement",
         "lounge_left": "Lounge visits left", "salary_account": "Which account is the salary account", "upcoming": "Upcoming payments", "highest": "Highest balance", "totals": "Total deposits and loans", "inactive": "Inactive products",
         "available_lower": "Available balance lower than expected", "min_charge": "Minimum balance charge", "account_info": "Account type and minimum balance", "txn_search": "Find a transaction"}
MIN_BALANCE = {"bsbda": 0, "digital": 0, "vikaas": 1000, "value": 10000, "platinum": 25000, "royale": 100000}  # Rates at a Glance, urban branches
DEBIT_CARD = {"bsbda": "RuPay Classic", "digital": "RuPay Platinum", "vikaas": "RuPay Classic", "value": "Visa Gold", "platinum": "Platinum Debit Card", "royale": "Royale Debit Card"}
CARD_FEE = {"altura": 199, "altura+": 499, "vetta": 2999, "zenith": 7999, "zenith+": 4999}


def topic(norm):
    return next((k for k, rx in TOPICS if rx.search(norm)), None)


# ---------------------------------------------------------------- finding a transaction
_ABOVE = re.compile(r"(above|more than|over|greater than)\D{0,4}(\d+)|(\d+)\s*(?:रुपये|रुपए|रिपिया|rupaye|rupees|rs|રૂપિયા|રૂપિયાથી)?\s*(se|से|सूं|થી)? ?(વધારે|વધુ|zyada|jyada|upar|ज्यादा|ज़्यादा|ज़्यादा|ऊपर)")
_SUM = re.compile(r"(?:₹|rs\.?|inr)\s*(\d{2,})|(?<!\d)(\d{3,6}) (?:रुपये|rupaye|rupees|का|ka|debit|किस|kis|से)")
_WORDS = [("salary", r"salary|सैलरी|वेतन|पगार|પગાર"), ("refund", r"refund|रिफंड"), ("upi", r"\bupi\b|यूपीआई"), ("atm", r"\batm\b|एटीएम"), ("neft", r"\bneft\b"), ("imps", r"\bimps\b")]
_DAYS = re.compile(r"(?:last|pichhle|past|पिछले) (\d+|seven|saat|सात|ten|das|दस|thirty|tees|तीस) (?:days|dino?n?|दिनों?|दिन)")
_NUM = {"seven": 7, "saat": 7, "सात": 7, "ten": 10, "das": 10, "दस": 10, "thirty": 30, "tees": 30, "तीस": 30}


def txn_filters(norm, text=""):
    """What the caller wants to find: {"above", "amount", "word", "days", "type", "only_last"}. Empty for "show my transactions"."""
    f = {}
    m = _ABOVE.search(norm)
    if m:
        f["above"] = float(m.group(2) or m.group(3))
    elif (m := _SUM.search(norm)):
        f["amount"] = float(m.group(1) or m.group(2))
    for word, rx in _WORDS:
        if re.search(rx, norm):
            f["word"] = word
            break
    m = _DAYS.search(norm)
    if m:
        f["days"] = int(_NUM.get(m.group(1)) or m.group(1))
    elif re.search(r"\byesterday\b|\bkal\b|कल|last night", norm):
        f["days"] = 1
    elif re.search(r"\btoday\b|\baaj\b|आज|this morning", norm):
        f["days"] = 0
    elif re.search(r"this week|is hafte|इस हफ्ते", norm):
        f["days"] = 7
    elif re.search(r"this month|is mahine|इस महीने|इण महीनै|આ મહિને", norm):
        f["days"] = 31
    if re.search(r"debit transaction|last debit|debit हुआ|debit hua|\bspend\b|\bspent\b|खर्च", norm):
        f["type"] = "DR"
    elif re.search(r"credited|credit hu|credit हु|refund|salary|पगार|પગાર", norm):
        f["type"] = "CR"
    m = re.search(r"(?:from|by) ([A-Z][a-z]{2,})\b", text) or re.search(r"\b([A-Z][a-z]{2,}) के नाम", text)
    if m and "word" not in f:
        f["word"] = m.group(1).lower()
    if re.search(r"last (debit |credit )?transaction\b|आखिरी transaction", norm):
        f["only_last"] = True
    return f


def find(txns, f):
    since = (date.today() - timedelta(days=f["days"])).isoformat() if "days" in f else ""
    hits = [t for t in txns if (t["date"] or "") >= since and t["amount"] > f.get("above", 0) and f.get("word", "") in t["description"].lower()
            and (f.get("type") in (None, t["type"])) and ("amount" not in f or abs(t["amount"] - f["amount"]) < 1)]
    return hits[:1] if f.get("only_last") else hits[:5]


# ---------------------------------------------------------------- answers
def answer(engine, s, kind):
    """The reply for one topic. `engine._read` goes through the control layer, as everywhere else."""
    L, say = s.lang, R.say
    read = lambda tool: engine._read(s, tool).data  # noqa: E731
    today = date.today().isoformat()

    def cant(team="cards", before=""):
        s.offer_dept = team
        return (before + " " if before else "") + say("cant_see", L, dept=R.word("dept", L, team))

    def done(what, text):
        s.done.append(what)
        return text + say("anything_else", L)

    if kind in ("hold_block", "unblock", "card_status", "international"):
        dc, cc = read("get_debit_card"), read("get_credit_card")
        if kind == "hold_block":
            s.pending = {"kind": "slot", "slot": "card_kind", "intent": "card_block", "slots": {}, "ask": lambda L: R.say("which_card", L, d=R.last4_spoken(dc["last4"]), c=R.last4_spoken(cc["last4"])) if cc else R.say("block_type", L)}
            if not cc:
                s.pending = None
                return say("nothing_blocked", L) + say("only_debit", L, last4=R.last4_spoken(dc["last4"]))
            return say("nothing_blocked", L) + s.pending["ask"](L)
        if kind == "unblock":
            return cant("cards", say("no_unblock", L))
        state = say("card_status", L, last4=R.last4_spoken(dc["last4"]), changes=engine._changes_text({k: dc[k] for k in ("atm", "pos", "ecom")}, L)) if not str(dc["status"]).startswith("Blocked") else say("already_blocked", L)
        if kind == "international":
            return cant("cards", state)
        return done("Shared debit card settings", state)
    if kind in ("account_info", "min_charge", "salary_account", "available_lower"):
        accs = read("get_accounts")
        if kind in ("available_lower", "salary_account"):
            return cant("deposits", say("your_accounts", L, list=engine._acc_list(accs, L)) if kind == "salary_account" else "")
        seen, parts = set(), []
        for a in accs:
            t = a["type"].lower()
            if t in seen or t not in MIN_BALANCE:
                continue
            seen.add(t)
            parts.append(say("account_info" if MIN_BALANCE[t] else "account_info_zero", L, type=a["type"], amount=R.inr(MIN_BALANCE[t]), card=DEBIT_CARD[t]))
        text = " ".join(parts) or say("your_accounts", L, list=engine._acc_list(accs, L))
        return cant("deposits", text) if kind == "min_charge" else done("Shared account type and minimum balance", text)
    if kind in ("fd_renew", "fd_break"):
        fd = read("get_fd")
        if not fd:
            return say("no_fd", L) + say("anything_else", L)
        return cant("deposits", engine._fd_text(fd, L) + (" " + say("fd_penalty", L) if kind == "fd_break" else ""))
    if kind in ("foreclosure", "emi_problem"):
        loan = read("get_loan")
        if not loan:
            return say("no_loan", L) + say("anything_else", L)
        if kind == "foreclosure":
            return cant("loans", say("loan_left", L, balance=R.inr(loan["balance"])))
        return cant("loans", engine._loan_text(loan, L))
    if kind.startswith("cc_") or kind == "lounge_left":
        cc = read("get_credit_card")
        if not cc:
            return say("no_cc", L) + say("anything_else", L)
        if kind == "cc_statement":
            return cant("cards", say("cc_statement", L, last4=R.last4_spoken(cc["last4"]), bill=R.spoken_date(cc["bill_date"], L), amount=R.inr(cc["outstanding"]), due=R.spoken_date(cc["due_date"], L)))
        fee = CARD_FEE.get(cc["type"].lower().replace(" plus", "+"))
        if kind == "cc_fee" and fee:
            return cant("cards", say("cc_fee", L, type=cc["type"], fee=R.inr(fee)))
        return cant("cards", engine._cc_text(cc, L) if kind in ("cc_min_due", "cc_payment") else "")
    # several products at once
    accs, fd, loan, cc = read("get_accounts"), read("get_fd"), read("get_loan"), read("get_credit_card")
    saved = sum(a["balance"] for a in accs)
    if kind == "totals":
        return done("Shared totals", say("totals", L, savings=R.inr(saved), fd=R.inr(fd["balance"] if fd else 0), total=R.inr(saved + (fd["balance"] if fd else 0)), loans=R.inr(loan["balance"] if loan else 0)))
    if kind == "highest":
        top = max(accs, key=lambda a: a["balance"])
        return done("Shared highest balance", say("highest", L, type=top["type"], last4=R.last4_spoken(top["last4"]), amount=R.inr(top["balance"])) + (" " + say("loan_left", L, balance=R.inr(loan["balance"])) if loan else " " + say("no_loan", L)))
    if kind == "inactive":
        return cant("deposits", engine._summary_text(read("get_summary"), L))
    dates = [(d, say(k, L, amount=R.inr(a), date=R.spoken_date(d, L))) for d, a, k in ((loan and loan["due_date"], loan and loan["emi"], "due_emi"), (cc and cc["due_date"], cc and cc["outstanding"], "due_card"), (fd and fd["maturity_date"], fd and fd["balance"], "due_fd")) if d]
    soon = sorted(x for x in dates if today <= x[0] <= (date.today() + timedelta(days=7)).isoformat())
    later = sorted(x for x in dates if x[0] > today)
    text = " ".join(t for _, t in soon) if soon else say("nothing_due", L) + (" " + say("next_due", L) + later[0][1] if later else "")
    return done("Checked what is due in the next 7 days", text)
