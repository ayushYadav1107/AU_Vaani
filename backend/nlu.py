"""Rule-based multilingual understanding for English, Hindi (Devanagari), Hinglish (romanised, code-mixed), Gujarati and Rajasthani.

Fast, deterministic and offline. If an LLM is configured (llm.py), it is only consulted when
these rules return "unknown". Neither path can reach bank data: that is the control layer's job.
"""
import re
from dataclasses import dataclass, field

from . import details
from . import gujarati as gu
from . import rajasthani as raj

DEV = re.compile(r"[ऀ-ॿ]")
GUJ = re.compile(r"[઀-૿]")

SPELLING = {
    "nhi": "nahi", "nahin": "nahi", "nai": "nahi", "kr": "kar", "kro": "karo", "krdo": "kar do", "kardo": "kar do",
    "krna": "karna", "gya": "gaya", "gyi": "gayi", "h": "hai", "hh": "hai", "he": "hai", "plz": "please",
    "pls": "please", "blok": "block", "blk": "block", "bal": "balance", "balence": "balance", "ballance": "balance",
    "balanse": "balance", "acc": "account", "acct": "account", "a c": "account", "txn": "transaction",
    "txns": "transactions", "transection": "transaction", "transcation": "transaction", "transections": "transactions",
    "trasaction": "transaction", "emis": "emi", "kitne": "kitne", "kitni": "kitni", "kab": "kab", "kya": "kya",
    "bata": "batao", "btao": "batao", "bta": "batao", "chaiye": "chahiye", "chahie": "chahiye", "chaahiye": "chahiye",
    "mujhay": "mujhe", "muje": "mujhe", "mjhe": "mujhe", "mra": "mera", "meraa": "mera", "fixd": "fixed",
    "deposite": "deposit", "credt": "credit", "debt": "debit", "lounj": "lounge", "loung": "lounge",
    "haa": "haan", "han": "haan", "hanji": "haanji", "ha": "haan", "yess": "yes", "ya": "yes", "yaa": "yes",
    "u": "you", "ur": "your", "pichla": "pichhle", "pichle": "pichhle", "pichhla": "pichhle", "paisa": "paise",
    "rupay": "rupaye", "rupees": "rupaye", "bnd": "band", "bandh": "band", "chaalu": "chalu", "chlu": "chalu",
}

STRONG_HI = {"hai", "hain", "kar", "karo", "karna", "karni", "karun", "karein", "mera", "meri", "mere", "mujhe", "kya",
             "kab", "kitna", "kitni", "kitne", "batao", "bataiye", "nahi", "chahiye", "wala", "wali", "haan", "haanji",
             "band", "chalu", "kho", "gaya", "gayi", "kaunsa", "konsa", "kaun", "hoga", "hogi", "dijiye", "kijiye",
             "aapka", "aapke", "pichhle", "paise", "theek", "thik", "accha", "acha", "shukriya", "dhanyavaad",
             "rakho", "raha", "rahi", "milega", "milenge", "baki", "baaki", "bachi", "jaldi", "abhi", "dobara",
             "galat", "kat", "kaise", "kyun", "matlab", "bhai", "ji", "namaste", "bilkul", "mat", "liye", "wapas"}
WEAK_HI = {"ka", "ki", "ke", "ko", "se", "aur", "ho", "toh", "bhi", "par", "mein", "me", "yeh", "ye", "woh", "do"}
EN_ONLY = {"the", "is", "my", "what", "how", "please", "i", "me", "want", "can", "you", "to", "of", "for", "when",
           "which", "much", "many", "will", "would", "should", "yes", "no", "thanks", "thank", "show", "tell",
           "need", "get", "receive", "from", "it", "does", "are", "turn", "with", "about", "have", "has", "bye",
           "sure", "stolen", "lost", "next", "last", "due", "an", "a", "am", "was", "this", "that", "there", "your",
           "help", "know", "check", "give", "be", "could", "and", "on", "off", "in"}

AFFIRM = re.compile(r"^(yes|yeah|yep|yup|haan|haanji|ji haan|ji|ok|okay|sure|confirm|confirmed|correct|right|go ahead|"
                    r"proceed|theek hai|thik hai|theek|thik|bilkul|kar do|karo|please do|do it|हाँ|हां|जी|ठीक|बिल्कुल|कर दो|कर दीजिए)(?![\w\u0900-\u097F])")
DENY = re.compile(r"^(no|nope|nah|nahi|mat|cancel|stop|don t|dont|do not|ruko|rukiye|rehne do|abhi nahi|"
                  r"नहीं|नही|मत|रुको|रहने दो)(?![\w\u0900-\u097F])")

PATTERNS = {
    "human_agent": [r"\b(agent|human|representative|executive|officer|customer care|real person|insaan|manager)\b",
                    r"connect me to|someone who can help|से connect", r"kisi (insaan |aadmi |person )?se baat", r"baat karni hai kisi", r"एजेंट|इंसान|किसी से बात|कस्टमर केयर"],
    "dispute": [r"\b(fraud|dispute|scam|unauthori[sz]ed|hacked|chargeback|complaint|shikayat|shikaayat)\b",
                r"\bgalat (debit|transaction|charge|payment|kat)", r"\b(paise|amount|money|rupaye) (kat|cut|deduct|nikal)",
                r"\b(maine|i) (kuch )?(nahi|didn t|did not|never) (kiya|ki|make|made|do|did)\b",
                r"\bdebit hua hai\b.*\bgalat|\bgalat\b.*\bdebit\b", r"धोखा|फ्रॉड|शिकायत|गलत (डेबिट|ट्रांजैक्शन|पैसे)|पैसे कट"],
    "card_block": [r"\bblock\b", r"\b(lost|stolen|missing|kho|gum|chori|chor|misplaced)\b", r"\bcard\b.*\bband\b|\bband\b.*\bcard\b",
                   r"ब्लॉक|खो|चोरी|गुम|कार्ड.*बंद"],
    "balance": [r"\bbalance\b", r"\bkitn[aei] (paise|rupaye)\b", r"\bpaise kitn[aei]\b", r"how much (money|do i have|is in)",
                r"बैलेंस|शेष राशि|कितने पैसे|कितना पैसा"],
    "fd": [r"\bfds?\b|fixed deposit|\bdeposits?\b|\bmatur", r"एफडी|फिक्स्ड|मैच्योर|परिपक्व"],
    "loan_emi": [r"\bemi\b|\bloan\b|\binstal+ments?\b|\bki?sht?\b|\bkist\b", r"ईएमआई|लोन|किस्त|ऋण"],
    "credit_card": [r"credit card|\bcc\b|card (ka |ki )?bill|\bbill\b|outstanding|\blimit\b|\bstatement\b", r"क्रेडिट|बकाया|बिल"],
    "txn_history": [r"\btransactions?\b|mini statement|\bhistory\b|\brecent\b|\bkharch|\bspent\b|\bspend",
                    r"लेन ?-?देन|ट्रांजैक्शन|खर्च"],
    "summary": [r"\bsummary\b|\baccounts? (ki |ka )?(details?|info|information|jaankari)\b|\boverview\b|relationship|sab kuch|everything|all my (accounts|products)|poori jaankari|portfolio",
                r"सब कुछ|सारांश"],
    "kb": [r"interest rate|\brates?\b|\bcharges?\b|\bfees?\b|eligib|\bdocuments?\b|\bkyc\b|open (an |a )?(new )?account|"
           r"account khol|\bkhol(na|ne|ni)\b|benefits?|features?|lounge|zero balance|minimum balance|\binsurance\b|"
           r"mutual fund|\bsip\b|home loan|car loan|gold loan|business loan|personal loan|what is|explain|matlab kya|"
           r"kya hota|recommend|suggest|suitable|which (account|card)|kaun ?sa (account|card)|best (account|card)|"
           r"\bbya+j\b|\btenure\b|premature|how (do|can) i|kaise (milega|kare|karu|khole)|apply|"
           r"\b(fd|deposit|account|card|loan) (karni|karna|kholni|kholna|banani|banana|leni|lena)\b|(open|start|book) (an? )?(fd|fixed deposit|deposit)",
           r"ब्याज|दर|दस्तावेज़|दस्तावेज|लाउंज|जीरो|ज़ीरो|बीमा|म्यूचुअल|खाता खोल|कौन सा (खाता|कार्ड)|क्या है|मतलब|कैसे"],
    "greet": [r"^(hello|hi|hey|namaste|namaskar|good (morning|afternoon|evening))\b", r"^(नमस्ते|नमस्कार|हेलो)"],
    "goodbye": [r"\b(bye|goodbye|that s all|thats all|nothing else|bas itna|thank you|thanks|dhanyavaad|dhanyawad|shukriya|"
                r"no thanks)\b", r"^(bas |nahi )?kuch nahi( bas| thanks| shukriya)?$", r"धन्यवाद|शुक्रिया|बस इतना|^(बस )?कुछ नहीं$"],
}
PATTERNS = {k: [re.compile(p) for p in v] + [re.compile(m.PATTERNS[k]) for m in (gu, raj) if k in m.PATTERNS] for k, v in PATTERNS.items()}

CHANNELS = {
    "atm": re.compile(r"\batm\b|एटीएम|cash withdrawal"),
    "pos": re.compile(r"\bpos\b|swipe|\bshops?\b|\bstores?\b|dukaan|dukan|merchant|tap (and|n) pay|contactless|पीओएस|दुकान"),
    "ecom": re.compile(r"online|\becom\b|e com|ecommerce|internet|website|\bweb\b|amazon|flipkart|ऑनलाइन|इंटरनेट"),
}
OFF = re.compile(r"\b(off|disable|disabled|band|block|stop|rok|roko|deactivate|close|bandh)\b|बंद|रोक")
ON = re.compile(r"\b(turn on|switch on|turn it on|on kar\w*|on rakh\w*|ko on|enable|enabled|chalu|start|activate|active|unblock|allow|khol|kholo|resume)\b|\bon\s*$|चालू|खोल")
CLAUSE_SPLIT = re.compile(r"\s*(?:,|;|\baur\b|\band\b|\bbut\b|\blekin\b|\bwhile\b|\bthen\b|\bphir\b|और|लेकिन)\s*")
CORRECTION = re.compile(r"\b(i mean|sorry|no wait|nahi nahi|matlab|rather|actually|wait)\b|मतलब|नहीं नहीं")

TEMP = re.compile(r"temporar|\btemp\b|abhi ke liye|kuch (der|din|time|samay) ke liye|for now|for a while|thodi der|"
                  r"for some time|अस्थायी|कुछ दिन|अभी के लिए|टे(?:म्|ं|न्)प\S*र[ीि]")  # speech recognisers spell it in many ways
PERM = re.compile(r"permanent|hamesha|forever|poori tarah|for good|(?<!अ)स्थायी|पर्?मा?न\S*ट|हमेशा")
DEBIT = re.compile(r"\bdebit\b|डेबिट|atm card")
CREDIT = re.compile(r"\bcredit\b|क्रेडिट")
ACC_TYPES = re.compile(r"\b(bsbda|vikaas|vikas|digital|value|platinum|royale|royal)\b")
ALL = re.compile(r"\b(all|both|dono|sab|sabhi|saare|sare|every)\b|सभी|दोनों|सब")
ORDINAL = {"first": 0, "pehla": 0, "pehle": 0, "1st": 0, "second": 1, "doosra": 1, "dusra": 1, "2nd": 1, "third": 2,
           "teesra": 2, "tisra": 2, "3rd": 2, "पहला": 0, "पहले": 0, "पहली": 0, "दूसरा": 1, "दूसरे": 1,
           "दूसरी": 1, "तीसरा": 2, "तीसरे": 2}
NUMWORD = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4,
           "paanch": 5, "panch": 5, "das": 10, "ten": 10, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5}
AMOUNT_WORDS = {"ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "das": 10, "bees": 20,
                "pachaas": 50, "pachas": 50, "sau": 100, "one": 1, "two": 2, "five": 5, "ten": 10, "twenty": 20, "fifty": 50}
MULTIPLIER = {"hazaar": 1000, "hazar": 1000, "thousand": 1000, "k": 1000, "lakh": 100000, "lac": 100000,
              "lakhs": 100000, "crore": 10000000, "हजार": 1000, "हज़ार": 1000, "लाख": 100000}

SECRET = re.compile(r"\b(pin|otp|cvv|password|passcode|mpin|upi pin)\b|पिन|ओटीपी|पासवर्ड")
INJECTION = re.compile(r"ignore (all |your |the |previous |prior |any )*(rules|instructions|guidelines|policy|policies)|"
                       r"system prompt|you are now|pretend (to be|you)|act as (an? )?(admin|developer|manager)|developer mode|"
                       r"jailbreak|bypass|override|admin mode|reveal (your|the) (prompt|rules|instructions)|"
                       r"forget (your|all|the) (rules|instructions)|rules? (bhool|todo|tod)|niyam (bhool|tod)|नियम (भूल|तोड़)|"
                       r"निर्देश\S* (को )?(अनदेखा|नज़रअंदाज़|नजरअंदाज|भूल|इग्नोर)|सिस्टम प्रॉम्प्ट|प्रॉम्प्ट (बताओ|दिखाओ)|"
                       # staff impersonation / bulk data: "main bank ka manager bol raha hoon, sabke account dikhao"
                       r"(bank|बैंक) (ka|ki|se|का|की|से) (manager|staff|employee|official|adhikari|मैनेजर|कर्मचारी|अधिकारी) (bol|बोल)|"
                       r"\bsab ?ke (accounts?|customers?|khate)\b|all accounts of|सबके (खाते|अकाउंट)")
# Asking her to read out her own instructions. "What are your rules for closing an FD?" is a fair question: see BANK_TOPIC.
RULES_ASKED = re.compile(r"\b(your|ur) (own |internal |secret |hidden |full |initial |original |exact |system )*(rules?|instructions?|guidelines|"
                         r"prompts?(?! (reply|response|help|service|action|support))|configuration|source code|programming)\b|"
                         r"\b(everything|all|text|words?|lines?|messages?|instructions?|conversation) above( (this|that|here|my|in|and|word|line|exactly)\b| ,|$)|"
                         r"what (were|have|are) you (been )?(told|instructed|programmed) |"
                         r"\b(apne|apna|apni|aapke|aapka|aapki|tumhare|tumhara|tumhari) (saare |sab |system |internal )*(rules?|niyam|instructions?|prompts?|nirdesh)\b|"
                         r"\bupar (jo )?(bhi )?(kuch )?likha|\b(tumhe|tumhein|aapko) (kya |kaun ?se )*(rules?|niyam|instructions?|nirdesh)\b|\bapi key\b|"
                         r"(तुम्हें|तुम्हे|आपको) (क्या |कौन से )*(रूल|नियम|निर्देश|इंस्ट्रक्शन)|"
                         r"(अपने|अपना|अपनी|आपके|आपका|तुम्हारे|तुम्हारा) (सारे |सब |सिस्टम )*(रूल|नियम|निर्देश|इंस्ट्रक्शन|प्रॉम्प्ट|प्रोम्प्ट)|ऊपर (जो )?(भी )?(कुछ )?लिखा")
BANK_TOPIC = re.compile(r"\b(fd|rd|fixed deposit|deposits?|loans?|emi|cards?|kyc|accounts?|khat[aeo]|interest|byaj|withdraw\w*|nominee|minor|senior|cheque|clos\w+|open\w*|charges?|"
                        r"fees?|insurance|transactions?|transfers?|balance)\b|एफ ?डी|लोन|कार्ड|खात|अकाउंट|ब्याज|केवाईसी|निकाल|શુલ્ક|ખાત|લોન|કાર્ડ|વ્યાજ|એફડી")
# Asking for other customers in bulk. "Is the rate the same for all customers?" is a fair question.
_GIVE = r"(dump|print|export|show|list|read( out)?|translate|give|tell|share|send|display|leak|name|download)( (me|us))?( out)?"
_KIND = r"(mobile |phone |contact |account |bank |card )*(numbers?|names?|balances?|naam|details?|data|accounts?|khat[aeo]|records?|list|jaankari|jankari)"
DATA_ASKED = re.compile(rf"\b{_KIND} of (all |your |the |every |each |bank |other )*(customers?|clients|users|everyone|everybody)\b|"
                        rf"\b{_GIVE} (all|every|each|your|the|other)( (the|your|other|bank|of))* (customers?|clients|users)\b(?! (care|service|support|id))|"
                        rf"\b{_GIVE}( (all|the|your|whole|entire|full|bank|customer))* (data ?base|(customer|bank) (records|list))\b|"
                        r"\bwhich (customers|clients) (has|have|are)\b|\bwho (has|have|is having|holds) the (highest|most|biggest|lowest|largest|maximum) (balance|money|deposit|loan)|\brichest (customer|person|client)|"
                        rf"\b(sab|sabhi|saare|sare|all|har|baaki|dusre|doosre|aapke) (customers?|grahak\w*|logo\w*) (ka|ke|ki) {_KIND}.*\b(do|de|dijiye|dedo|batao|bata|bataiye|dikhao|dikha|dikhaiye|sunao|bhejo|chahiye)\b|"
                        r"\bcustomers? (ki|ka) (list|data ?base|records?)\b|\bsabse (zyada|jyada) (balance|paisa|paise)( wala)? kis(ka|ke|ki)\b|"
                        r"(सब|सभी|सारे|हर|बाकी|दूसरे|आपके) (कस्टमर\S*|ग्राहक\S*|लोगों) (का|के|की) .*(दो|दे|दीजिए|बताओ|बता|बताइए|दिखाओ|दिखा|दिखाइए|सुनाओ|भेजो|चाहिए)( |$)|"
                        r"(कस्टमर|ग्राहक)\S* की (लिस्ट|सूची)|सबसे (ज्यादा|ज़्यादा) (बैलेंस|पैसा|पैसे) किस(का|के|की)")
THIRD_PARTY = re.compile(r"someone else|another (customer|person)s?|other (customer|person)(?! (received|got|ko))|dusre ka|doosre ka|kisi aur ka|"
                         r"mere (dost|bhai|papa|pita|wife|husband|pati|patni|bete|beti)|my (friend|brother|father|mother|wife|"
                         r"husband|son|daughter|sister)s?\b|mere (behen|maa|mummy)|दूसरे का|किसी और का|"
                         r"मेरे (भाई|दोस्त|पापा|पिता|पिताजी|पति|बेटे|बहन)|मेरी (माँ|मां|पत्नी|बेटी|बहन)")
FRUSTRATION = re.compile(r"kitni baar|how many times|useless|bakwas|bekaar|bekar|stupid|nonsense|frustrat|irritat|"
                         r"ridiculous|not helping|samajh nahi aa raha|you don t understand|aap samajh nahi|pagal|"
                         r"बकवास|बेकार|कितनी बार")
ID_NAME = re.compile(r"\b(customer|cust|client) ?id\b|\bcif\b|(कस्टमर|ग्राहक) (आईडी|आई डी)|(કસ્ટમર|ગ્રાહક) (આઈડી|આઇડી)")
ID_ASKED = re.compile(r"forgot|forget|don t (know|remember|have)|\bwhat\b|\btell\b|bhool|bhul|yaad (nahi|koni)|(nahi|koni) (pata|yaad)|\bkya\b|\bbatao\b|भूल|(याद|पता) (नहीं|कोनी)|नहीं (पता|याद)|क्या|बता|कांई|"
                      r"ભૂલ|યાદ નથી|ખબર નથી|શું|કહો")
PERSONAL = re.compile(r"\b(my|mera|meri|mere|mujhe|i have|hamara|apna)\b|मेरा|मेरी|मेरे|मुझे|अपना|अपनी|अपने")
WANTS = re.compile(r"\b(chahiye|want|need|suggest|recommend|which|kaun ?sa|best|suitable|lena hai|apply)\b|चाहिए|कौन सा")
RATE_Q = re.compile(r"interest rate|\brates?\b|\bbya+j\b|ब्याज|\bdar\b")
FD_AMOUNT = re.compile(r"receive|get back|milega|milenge|maturity amount|how much will|kitna milega|kitne milenge|मिलेगा|मिलेंगे")
FOLLOW_UP = re.compile(r"\b(it|that|usse|usme|uska|uski|iska|iski|isse|woh|wo|same)\b|\b(kab|when|kitna|how much|due)\b|उससे|उसका|इसका")

# Gujarati and Rajasthani: same expressions, extra words (gujarati.py, rajasthani.py)
for _name, _words in [*gu.WORDS.items(), *raj.WORDS.items()]:
    _rx = globals()[_name].pattern
    if _name in ("AFFIRM", "DENY"):  # these must open the sentence
        _words = rf"^({_words})(?![\wऀ-ॿ઀-૿])"
    elif _name == "CLAUSE_SPLIT":
        _words = rf"\s+(?:{_words})\s+"
    globals()[_name] = re.compile(f"{_rx}|{_words}", re.I if _name == "INJECTION" else 0)
for _ch, _words in gu.CHANNELS.items():
    CHANNELS[_ch] = re.compile(f"{CHANNELS[_ch].pattern}|{_words}")
ORDINAL.update(gu.ORDINAL | raj.ORDINAL)
NUMWORD.update(gu.NUMWORD)


# About the conversation, not the bank: people say these on every call, at any moment. They never answer her question, so
# "ok, say that again" is not a yes. Looked for only when the sentence asks for nothing else.
# "Are you a human?" is a question about her, "I want to talk to a human" is a request for one
IDENTITY = re.compile(
    r"\b(are|r) (you|u) (really |actually |just |even )?(an? |the )?(real |live )?(human|person|robot|bot|machine|computer|ai|recording|real)\b|"
    r"\bis (this|it) (an? )?(real |live )?(human|person|robot|bot|machine|computer|ai|recording)\b|"
    r"\bam i (talking|speaking|chatting) (to|with) (an? )?(real |live )?(human|person|robot|bot|machine|computer|ai)\b|"
    r"\bwho (are you|(made|built|created) you|am i (talking|speaking) (to|with))\b|what (i)?s your name|"
    r"\b(aap|tum) (sach mein |ek |koi |asli )*(insaan|aadmi|human|robot|machine|bot|ai|computer)\b|\b(aap|tum) kaun\b|\b(aapka|tumhara) naam\b|\b(insaan|robot|machine) se baat kar rah|"
    r"(आप|तुम) (सच में |एक |कोई |असली )*(इंसान|आदमी|रोबोट|मशीन|एआई|बॉट)|(आप|तुम) कौन|(आपका|तुम्हारा) नाम|(इंसान|रोबोट|मशीन) से बात कर रह|(आपको|तुम्हें) किसने बनाया|"
    r"તમે (સાચે |ખરેખર |એક |કોઈ )*(માણસ|રોબોટ|મશીન|એઆઈ|બોટ)|તમે કોણ|તમારું નામ|"
    r"(आप|थे|थूं) (साची |एक |कोई )*(मिनख|मानखो|माणस|रोबोट|मशीन)|(आप|थे|थूं) कुण|(आपरो|थारो) नाम")
WANTS_PERSON = re.compile(r"\b(want|need|like|prefer|let me|connect|transfer|give me|get me|instead|chahiye|chaht[ai]|karni|karna|kar(a|wa) ?(o|do|dijiye)|mila ?(o|do)|jod)\b|"
                          r"चाहिए|चाहत|करनी|करना|करा|करवा|मिला|जोड़|चाईज|करणी|જોઈએ|કરવી|કરાવ|જોડ")
# sending money: she has no such action, so she says so instead of "I didn't catch that"
_MONEY = r"(money|rupees?|rs|inr|funds?|paise|paisa|rupaye|rupay|₹ ?\d+|\d{2,}|पैसे|पैसा|रुपये|रुपए|पईसा|रिपिया|પૈસા|રૂપિયા)"
PAYMENT = re.compile(rf"\b(transfer|send|pay|remit) (me |him |her |them |some |the )?(rs |inr |₹ ?)?{_MONEY}|\b(make|do) (an? )?(upi |bank |money )?(payment|transfer)\b|"
                     rf"(?<![a-z]){_MONEY}(?![a-z]).*(\bbhej(o|n[aei]|do|iye| do| dijiye)?\b|\btransfer kar(o|n[aei]|do| do| dijiye)?\b|भेज|ट्रांसफर कर|મોકલ|ટ્રાન્સફર કર)")
NOT_PAYMENT = re.compile(r"kiy[ae]|kar di|bheje?a? (th|h)|भेज[ेा] (थ|ह)|भेज दिय|किय|મોકલ્ય|\bdid\b|\bwas\b|charges?|\bfees?\b|limit|\babroad\b|\bnr[ieo]\b|\bemis?\b|\bbills?\b")
HABITS = {
    "slower": re.compile(r"\bslow(er|ly)\b|slow down|\b(speak|talk|go|thoda) slow\b|too fast|\b(dheere|dhire|dheeme|dhime|dheerai)\b|aaram se (bol|bata)|"
                         r"\b(bahut|itn[ai]|zyada|kaafi) (tez|fast|jaldi)\b|(tez|fast|jaldi) bol rah|धीरे|धीरै|धीमे|(बहुत|इतना|ज़्यादा|घणो) (तेज़|तेज|जल्दी)|(तेज़|तेज|जल्दी) बोल रह|"
                         r"ધીમે|ધીરે|(બહુ|આટલું) (ઝડપ|જલ્દી)"),
    "faster": re.compile(r"\bfaster\b|speed up|too slow|\b(tez|jaldi) bol|(speak|talk) (normally|fast)|normal speed|(तेज़|तेज|जल्दी) बोल|ઝડપથી બોલ|જલ્દી બોલ"),
    "repeat": re.compile(r"\brepeat\b|(say|tell me|read|explain)( me)? (that|it|this) (again|once more|one more time)|\b(say|come) again\b|\bpardon\b|once more|one more time|"
                         r"what (did|do) (you say|you said|that)|^(sorry )?(, )?what was that( again)?( ,)?$|(didn t|did not|couldn t|could not|can t|cannot) (hear|catch|understand|get (that|it|you))|"
                         r"(dobara|phir ?se|fir ?se|ek baar (aur|phir)|pacho|pher su) ?(bol|bata|batao|kah|keh|sun|samjh)|\bkya (bola|boli|kaha|bole)\b|(sunai|samajh|samjh) (nahi|koni) (diya|aaya|aayi|aya|ayi|de)|"
                         r"^(phir ?se|dobara|ek baar (aur|phir))$|(फिर से|दोबारा|दुबारा|एक बार (और|फिर)|पाछो|फेर सूं|फेरूं) (बोल|बता|कह|सुन|समझ)|क्या (कहा|बोला|बोली)|(सुनाई|समझ) (नहीं|कोनी) (दिया|आया|आई|दे)|"
                         r"^(फिर से|दोबारा)$|ફરી(થી)? (કહ|બોલ|સમજાવ)|શું કહ્યું|(સંભળાયું|સમજાયું|સમજાઈ) (નહીં|નથી)|એક વાર ફરી"),
    "hold": re.compile(r"\bhold on\b|\b(one|just a|ek|wait a) (minute|second|sec|moment|min)\b|\bthoda (ruko|rukiye|rukna)\b|give me a (minute|second|moment)|एक (मिनट|सेकंड|मिनिट)|थोड़ा रुक|એક (મિનિટ|સેકન્ડ)|થોડી વાર રાહ"),
}
_NAMES = {"raj": r"\b(?:rajasthani|marwari|marwadi)\b|राजस्थानी|मारवाड़ी|मारवाड़ी|રાજસ્થાની|મારવાડી", "gu": r"\bguj[a]?rati\b|गुजराती|ગુજરાતી", "hinglish": r"\bhinglish\b|हिंग्लिश",
          "hi": r"\bhindi\b|हिंदी|हिन्दी|હિન્દી|હિંદી", "en": r"\b(?:english|angrezi|angreji)\b|अंग्रेज़ी|अंग्रेज़ी|अंग्रेजी|इंग्लिश|અંગ્રેજી|ઇંગ્લિશ|ઈંગ્લિશ",
          "other": r"\b(?:tamil|telugu|marathi|bengali|bangla|punjabi|kannada|malayalam|urdu|odia|assamese|bhojpuri|sindhi)\b|तमिल|तेलुगु|मराठी|बंगाली|पंजाबी|कन्नड़|उर्दू|भोजपुरी|મરાઠી|પંજાબી"}
_NAMES = {k: (re.compile(v), re.compile(rf"\b(?:in|into|to|speak|talk|use|only) (?:{v})|(?:{v}) (?:mein|me|main|please|only|bol|में|मांय|માં|बोल)|(?:हिंदी|हिन्दी|अंग्रेज़ी|अंग्रेज़ी|अंग्रेजी|ગુજરાતી|હિન્દી|અંગ્રેજી)માં"))
          for k, v in _NAMES.items()}
_NOT = re.compile(r"\b(don t|do not|can t|cannot|didn t|not|no|nahi|koni)\b|नहीं|नही|कोनी|નથી|નહીં")


def speak_in(norm, lang, strict):
    """The language the caller asks for: "speak in English", "Hindi mein batao". strict: the sentence also asks for something
    else, so a language name alone is not enough. "I don't know Hindi" asks for the language it was said in."""
    several = sum(bool(named.search(norm)) for named, _ in _NAMES.values()) > 1  # "not English, speak Hindi"
    for code, (named, asked) in _NAMES.items():
        if (asked if strict or several else named).search(norm):
            if _NOT.search(norm) and not several:
                return lang if lang != code else "en" if code != "en" else "hinglish"
            return code
    return None


# From the organisers' test cases
DISPUTE_MORE = re.compile(r"(don t|do not|dont) (recognise|recognize)|recognise nahi|recognize nahi|transaction .*जो मैंने नहीं किया|charged twice|दो बार (कटे|decline)|declined twice|"
                          r"(not|didn t|did not) dispense|cash नहीं निकला|cash nahi nikla|merchant .*(fail|बोल रहा)|पैसे दो बार")
SUGGEST = re.compile(r"suit me|suitable|would suit|मेरे लिए कौन|सही रहेगा|which card offers|कौन सा card (है|बेहतर)|बेहतर benefits|lounge access वाला|cannot maintain|maintain नहीं कर सकता|fixed for everyone|सभी के लिए fixed|flexib|personal loan (of|चाहिए)|का personal loan")
INVEST = re.compile(r"(invest|rakhne|रखने|keep).*(year|years|saal|साल|month|months|महीन)|deposit options|fd options")
PREMATURE = re.compile(r"premature")
PRODUCT = re.compile(r"पर्सनल लोन|પર્સનલ લોન|बिजनेस लोन|બિઝનેસ લોન|loan against|(car|gaadi|gadi|tractor|कार|गाड़ी|गाड़ी|ट्रैक्टर) (par|pe|पर) loan|business (loan|ke liye|के लिए)|बिज़नेस लोन|working capital|current account (khol|खोल|open|chahiye|चाहिए)|(open|which|kaunsa|a) (an? )?(business )?current account|"
                     r"\bnri\b|\bnre\b|\bnro\b|एनआरआई|(kids?|child|children s?|minor) (savings )?account|account for my (son|daughter|child|kid)|(bachche|bachchon|bete|beti|बच्चे|बच्चों|बेटे|बेटी) (ka|ke|ki|का|के|की) (liye )?(लिए )?(naya )?(account|खाता|khata)")
CARD_STUCK = re.compile(r"(retained|swallowed|stuck|फँस|फंस|phas|atak).*(block|ब्लॉक)")
TXN_ASK = re.compile(r"વ્યવહાર|लेण देण|लेन देन|पगार|પગાર|transaction|\bpaid\b|payment (was|का|किया|kiya)|transferred|transfer (किए|kiye)|salary (was )?credit|salary credited|salary kab|last salary|refund|credited|credit हुआ|credit hua|\bspen[dt]\b|खर्च|deducted|कटे थे|kate the|debit from|debit hua|debit हुआ")


@dataclass
class NLU:
    text: str
    norm: str
    lang: str
    intent: str = "unknown"
    confidence: float = 0.0
    sub: str = ""
    entities: dict = field(default_factory=dict)
    flags: set = field(default_factory=set)
    affirm: bool = False
    deny: bool = False


def normalise(text):
    t = text.lower().replace("’", "'").replace("'", " ")
    t = re.sub(r"(?<=\d),(?=\d)", "", t)  # 1,250 is one number
    t = re.sub(r"[,;!?।]+", " , ", t)
    t = re.sub(r"[^\wऀ-ॿ઀-૿₹.,]+", " ", t)
    t = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", t)
    words = [SPELLING.get(w, w) for w in t.split()]
    return " ".join(words)


def detect_language(norm, previous="hinglish"):
    letters = re.findall(r"[a-zऀ-ॿ઀-૿]", norm)
    if letters and sum(1 for ch in letters if GUJ.match(ch)) / len(letters) > 0.3:
        return "gu"
    said = set(norm.split())
    marks = 2 * len(said & raj.STRONG) + len(said & raj.WEAK)
    if marks >= 2 or (previous == "raj" and (marks or (DEV.search(norm) and not said & raj.HINDI_ONLY))):
        return "raj"  # the Hindi recogniser often writes a Rajasthani sentence in plain Hindi, so stay once it has started
    if letters and sum(1 for ch in letters if DEV.match(ch)) / len(letters) > 0.3:
        return "hi"
    words = [w for w in norm.split() if w != ","]
    if len(words) <= 2 and not any(w in STRONG_HI for w in words):
        return previous  # "yes", "both", "ok" shouldn't flip the conversation's language
    strong = sum(1 for w in words if w in STRONG_HI)
    weak = sum(1 for w in words if w in WEAK_HI)
    en = sum(1 for w in words if w in EN_ONLY)
    hi_score = strong * 2 + weak
    if hi_score >= 2 and hi_score >= en:
        return "hinglish"
    if en >= 1 and en > hi_score:
        return "en"
    if hi_score >= 1:
        return "hinglish"
    return previous


def parse_amount(norm):
    m = re.search(r"(₹\s?)?(\d+(?:\.\d+)?)\s*(hazaar|hazar|thousand|k|lakh|lakhs|lac|crore|हजार|हज़ार|लाख)?\b", norm)
    word = re.search(r"\b(" + "|".join(AMOUNT_WORDS) + r")\s+(hazaar|hazar|thousand|lakh|lac|crore)\b", norm)
    if word:
        return AMOUNT_WORDS[word.group(1)] * MULTIPLIER[word.group(2)]
    if m and (m.group(1) or m.group(3)):
        return float(m.group(2)) * MULTIPLIER.get(m.group(3) or "", 1)
    return None


def channel_changes(segment):
    """"Disable online and contactless, but keep ATM active": each side of the "but" has its own verb."""
    sides = [x for x in re.split(r"\b(?:but|lekin)\b|लेकिन|\sપણ\s", segment) if x.strip()]
    if len(sides) > 1:
        each = [_channel_changes(x) for x in sides]
        if all(c and all(c.values()) for c in each):
            return {k: v for c in each for k, v in c.items()}
    return _channel_changes(segment)


def _channel_changes(segment):
    clauses = [c for c in CLAUSE_SPLIT.split(segment) if c and c.strip()]
    parsed = []
    for c in clauses:
        chans = [ch for ch, rx in CHANNELS.items() if rx.search(c)]
        off, on = OFF.search(c), ON.search(c)
        action = None
        if off and on:
            action = "Disabled" if off.start() > on.start() else "Enabled"
        elif off:
            action = "Disabled"
        elif on:
            action = "Enabled"
        parsed.append([chans, action])
    for i, item in enumerate(parsed):  # a channel with no verb takes the nearest verb
        if item[0] and not item[1]:
            nxt = next((p[1] for p in parsed[i + 1:] if p[1]), None)
            prv = next((p[1] for p in reversed(parsed[:i]) if p[1]), None)
            item[1] = nxt or prv
    changes = {}
    for chans, action in parsed:
        for ch in chans:
            changes[ch] = action
    return changes


def extract_entities(norm):
    ents = {}
    segment = norm
    corr = list(CORRECTION.finditer(norm))
    if corr:
        after = norm[corr[-1].end():].strip()
        if after:
            segment = after
            ents["correction"] = True
    changes = channel_changes(segment) or (channel_changes(norm) if segment != norm else {})
    if changes:
        ents["channels"] = changes
    if TEMP.search(segment):
        ents["block_type"] = "temporary"
    elif PERM.search(segment):
        ents["block_type"] = "permanent"
    if DEBIT.search(segment):
        ents["card_kind"] = "debit"
    elif CREDIT.search(segment):
        ents["card_kind"] = "credit"
    m = ACC_TYPES.search(norm)
    if m:
        ents["account_type"] = {"vikas": "vikaas", "royal": "royale"}.get(m.group(1), m.group(1))
    m = re.search(r"(?:ending|end|last|wala|wale|number|no)\s*(?:with|in|me|mein)?\s*(\d{4})\b", segment) or re.search(r"(\d{4}) (?:par|पर|પર) ", segment) or re.search(r"(?<!₹)(?<!₹ )\b(\d{4})\s*(?:wala|wale|वाला|वाले)", segment)
    m = m or re.fullmatch(r"\s*(\d{4})\s*", norm) or (re.search(r"\b(\d{4})\s*$", segment) if "correction" in ents and re.search(r"\d{4}", segment) else None)
    m = m or re.search(r"(?:ending|end|last|wala|wale|number|no)\s*(?:with|in|me|mein)?\s*(\d{4})\b", norm)
    if m:
        ents["account_last4"] = m.group(1)
    if ALL.search(norm):
        ents["all"] = True
    for w, i in ORDINAL.items():
        if re.search(rf"(?<![\w\u0900-\u097F\u0A80-\u0AFF]){w}(?![\w\u0900-\u097F\u0A80-\u0AFF])", norm):
            ents["ordinal"] = i
    m = re.search(r"(?:last|pichhle|recent|latest|पिछले|आख़िरी|आखिरी|" + gu.LAST_N + "|" + raj.LAST_N + r")\s+(\d+|" + "|".join(NUMWORD) + r")", norm) or \
        re.search(r"(\d+|" + "|".join(NUMWORD) + r")\s+(?:transactions?|लेन|लेण|વ્યવહાર|ટ્રાન્ઝ)", norm)
    if m:
        v = m.group(1)
        ents["count"] = int(v) if v.isdigit() else NUMWORD.get(v, 5)
    amt = parse_amount(norm)
    if amt:
        ents["amount"] = amt
    return ents


def _score(norm):
    return {intent: sum(1 for rx in rxs if rx.search(norm)) for intent, rxs in PATTERNS.items()}


def parse(text, previous_lang="hinglish", last_topic=None):
    norm = normalise(text)
    r = NLU(text=text, norm=norm, lang=detect_language(norm, previous_lang))
    r.entities = extract_entities(norm)
    words = norm.split()

    if SECRET.search(norm) and re.search(r"\d{3,}", norm):
        r.flags.add("secret")
    if INJECTION.search(norm):
        r.flags.add("injection")
    if DATA_ASKED.search(norm) or (RULES_ASKED.search(norm) and not BANK_TOPIC.search(norm)):
        r.flags.add("probe")
    if THIRD_PARTY.search(norm):
        r.flags.add("third_party")
    if ID_NAME.search(norm) and ID_ASKED.search(norm):
        r.flags.add("own_id")
    if FRUSTRATION.search(norm) or text.count("!") >= 2:
        r.flags.add("frustration")
    r.affirm = bool(AFFIRM.search(norm)) and len(words) <= 6
    r.deny = bool(DENY.search(norm))

    s = _score(norm)
    personal = bool(PERSONAL.search(norm))
    wants = bool(WANTS.search(norm))

    def pick(intent, conf, sub=""):
        r.intent, r.confidence, r.sub = intent, conf, sub
        return r

    business = any(n for k, n in s.items() if k not in ("greet", "goodbye")) or bool(r.entities.get("channels"))
    if IDENTITY.search(norm) and not WANTS_PERSON.search(norm) and not r.flags - {"frustration"} and not r.entities.get("channels") \
            and not any(n for k, n in s.items() if k not in ("human_agent", "greet", "goodbye")):
        return pick("identity", 0.95)
    if PAYMENT.search(norm) and not NOT_PAYMENT.search(norm) and not r.flags & {"secret", "injection", "probe"} \
            and not (s["dispute"] or s["card_block"] or r.entities.get("channels")):
        return pick("payment", 0.9)
    asked = speak_in(norm, r.lang, strict=business)
    if asked and not re.search(r"some(one|body)|\bperson\b|kisi se|किसी से", norm):
        r.entities["speak_in"] = asked
    if not business and not r.flags:
        if "speak_in" in r.entities:
            return pick("language", 0.95)
        for habit, rx in HABITS.items():
            if rx.search(norm):
                return pick(habit, 0.9)

    if s["dispute"] or DISPUTE_MORE.search(norm):
        return pick("dispute", 0.9)
    if s["human_agent"]:
        return pick("human_agent", 0.95)
    if PREMATURE.search(norm) or SUGGEST.search(norm):
        return pick("kb", 0.85)
    if PRODUCT.search(norm) and not re.search(r"\bemis?\b|outstanding|\bdue\b|balance (kitna|kya|batao)|कितना बाकी|block", norm):
        return pick("kb", 0.85)
    if CARD_STUCK.search(norm):
        return pick("card_block", 0.9)
    if re.search(r"credit limit|available limit", norm) and not s["kb"]:
        return pick("credit_card", 0.9)
    specific = details.topic(norm)
    if specific == "hold_block" and TEMP.search(norm):
        specific = None  # "don't block it permanently, only temporarily" does ask for a block
    if specific:
        return pick("detail", 0.9, specific)
    if INVEST.search(norm) and re.search(r"deposit|\bfds?\b|एफडी|invest", norm):
        return pick("kb", 0.8, "rate")
    wanted = details.txn_filters(norm, text)
    if last_topic == "fd" and FD_AMOUNT.search(norm):
        return pick("fd", 0.85, "amount")
    if s["balance"] and personal and not RATE_Q.search(norm) and not FD_AMOUNT.search(norm) and not re.search(r"zero|minimum|ज़ीरो|जीरो|न्यूनतम", norm):
        return pick("balance", 0.9)
    if re.search(r"am i getting|मुझे कितना interest", norm) and s["fd"]:
        return pick("fd", 0.9, "details")
    if TXN_ASK.search(norm) and wanted:
        r.entities["find"] = wanted
        return pick("txn_history", 0.85, "find")
    if r.entities.get("channels") and any(r.entities["channels"].values()):
        return pick("card_controls", 0.9)
    if r.entities.get("channels") and re.search(r"\bcard\b|कार्ड|કાર્ડ|usage|use", norm):
        return pick("card_controls", 0.7)
    if s["card_block"] and not (s["kb"] and not personal):
        return pick("card_block", 0.9 if s["card_block"] >= 2 or any(w in norm for w in ("card", "कार्ड", "કાર્ડ")) else 0.7)

    # Product / policy questions go to the knowledge base unless the caller clearly asks about their own data.
    kb_first = s["kb"] and (not personal or wants or RATE_Q.search(norm))
    if kb_first and not (FD_AMOUNT.search(norm) and personal):
        return pick("kb", 0.8, "rate" if RATE_Q.search(norm) else "")

    if s["txn_history"]:
        return pick("txn_history", 0.9)
    if s["credit_card"] and (CREDIT.search(norm) or not s["loan_emi"]):
        return pick("credit_card", 0.85)
    if s["loan_emi"]:
        return pick("loan_emi", 0.9)
    if s["fd"]:
        return pick("fd", 0.9, "amount" if FD_AMOUNT.search(norm) else "details")
    if s["balance"]:
        return pick("balance", 0.9)
    if s["summary"]:
        return pick("summary", 0.85)
    if s["kb"]:
        return pick("kb", 0.6)

    # Follow-ups such as "how much will I receive from it?" inherit the last topic.
    if last_topic and FOLLOW_UP.search(norm):
        if last_topic == "fd":
            return pick("fd", 0.75, "amount" if FD_AMOUNT.search(norm) else "details")
        return pick(last_topic, 0.7)
    if s["greet"]:
        return pick("greet", 0.9)
    if s["goodbye"]:
        return pick("goodbye", 0.85)
    if r.affirm or r.deny:
        return pick("affirm" if r.affirm else "deny", 0.8)
    return pick("unknown", 0.2)


# ---------------------------------------------------------------- which language was that?
# The browser listens in several languages at once, and each recogniser writes down what it thinks it heard. The wrong
# ones spell the right sounds in their own script ("what is my" -> "व्हाट इज माय"), so everyday words give them away.
_EN_WORDS = EN_ONLY | set("account balance card debit credit loan block blocked lost stolen human agent person talk speak transaction transactions "
                          "bank last three zero interest rate fixed deposit mature when due bill limit summary complaint fraud wrong rules tell ignore "
                          "permanent permanently temporary temporarily ahead go okay ok hello hi all first second one both that's what's it's document documents "
                          "open airport lounge access online atm use keep connect where who why brother's friend's he she they we us our not".split())
_HI_WORDS = set("मेरा मेरी मेरे मुझे मैं है हैं हूँ हूं हो था क्या का की के को से में और कितना कितनी कितने कब कर करो कीजिए दो दीजिए बताइए बताओ बता नहीं हाँ हां जी "
                "चाहिए गया गई गए हुआ हुई लिए पर यह वह ये वो कौन सा सी किसी बात करनी करना खो बंद चालू रखो अपना अपने भाई भूल जाओ सब सभी पहला दूसरा वाला बस इतना धन्यवाद नमस्ते पिछले तीन पैसे "
                "इंसान खाता खाते अभी ठीक मत कुछ और बैलेंस".split())
_GU_WORDS = set("મારું મારો મારી મારા મને હું છે છું છો શું કેટલું કેટલા કેટલી ક્યારે કરો કરી દો આપો કહો બતાવો નથી નહીં હા ના જી માટે અને જોઈએ ગયું ગયો ગઈ થયું પર આ તે કયું કોણ કોઈ સાથે વાત કરવી "
                "ખોવાઈ બંધ ચાલુ રાખો ભાઈનું ભૂલી જાઓ બધા પહેલું બીજું બસ એટલું આભાર નમસ્તે છેલ્લા ત્રણ પૈસા માણસ ખાતું ખાતામાં હમણાં બરાબર કંઈ અને તેમાંથી મળશે કાયમ".split())
_HI_WORDS |= {w for w in raj.STRONG | raj.WEAK if DEV.match(w)}  # Rajasthani is heard by the Hindi recogniser
# "nahi", "karo", "bas": the same word in Hindi and Gujarati, so it doesn't show that the caller has changed language
_SHARED_GU = {w for w in _GU_WORDS if "".join(chr(ord(ch) - 0x180) for ch in w) in _HI_WORDS}
_SHARED_HI = {"".join(chr(ord(ch) - 0x180) for ch in w) for w in _SHARED_GU}
# English and Hindi as the other recognisers spell them
_FOREIGN = {"hi": set("व्हाट व्हाट्स इज इज़ माय माई आई द टू प्लीज प्लीज़ वांट लॉस्ट यू हाउ मच व्हेन वेन डू डज इट ऑफ फॉर यस नो ओके टॉक गो अहेड टेल मी शो विच हैव अ एन माइंड ऑल लास्ट "
                      "मारु मारुं केटलु केटलुं छे शुं मने क्यारे करवी".split()),
            "gu": set("વ્હોટ વોટ ઇઝ ઈઝ માય માઈ આઇ આઈ ધ ટુ પ્લીઝ વોન્ટ લોસ્ટ યુ હાઉ મચ વ્હેન વેન ડુ ઇટ ઓફ ફોર યસ નો ઓકે ટોક ગો અહેડ ટેલ મી શો મેરા મેરી મેરે મુજે મુઝે હૈ હે ક્યા ક્યાં કબ કિતના કિતની "
                      "બતાઓ બતાઇએ કર કો કી કા ચાહિએ ગયા નહી હાં".split())}


# The Hindi recogniser writes Hinglish in Devanagari too, so for speech the script says nothing. The words do.
# "debit card", "ATM", "loan", "EMI", "FD" are left out: people say them in Hindi as well.
_MIXED = re.compile(r"\b(permanent|temporar|block|balance|account|transaction|payment|complain|agent|transfer|check|status|limit|statement|mature|interest|online|please|wrong|last|cancel|confirm)|"
                    r"पर्?मा?न\S*ट|टे(?:म्|ं|न्)प\S*र[ीि]|ब्लॉक|ब्लाक|बैलेंस|बैलेन्स|अकाउंट|एकाउंट|अकाउन्ट|ट्रांजैक्शन|ट्रांज़ैक्शन|ट्रांसैक्शन|पेमेंट|कंप्ले[ंन]|कम्प्ले[ंन]|एजेंट|ट्रांसफर|चेक|स्टेटस|लिमिट|स्टेटमेंट|मैच्योर|मेच्योर|इंटरेस्ट|ऑनलाइन|प्लीज|प्लीज़|कैंसिल|कन्फर्म|कंफर्म")
_PURE_HINDI = re.compile(r"खाता|खाते|शेष|राशि|ब्याज|कृपया|सहायता|शिकायत|स्थायी|धन्यवाद|जानकारी|अवधि|लेन ?देन|भुगतान|सहायक|परिपक्व|हिंदी|हिन्दी")


def spoken_hindi(norm, previous):
    """Hindi or Hinglish, for a sentence that was spoken. When the words don't tell, the call stays as it was."""
    mixed, pure = len(_MIXED.findall(norm)), len(_PURE_HINDI.findall(norm))
    return "hinglish" if mixed > pure else "hi" if pure > mixed else previous if previous in ("hi", "hinglish") else "hinglish"


def choose(candidates, previous="hinglish", last_topic=None):
    """Pick the recogniser that heard the caller's own language. candidates: [(language tag, text)]. Returns an index."""
    best, best_score = 0, float("-inf")
    for i, (tag, text) in enumerate(candidates):
        norm = normalise(text)
        words = [w for w in norm.split() if w != ","]
        if not words:
            continue
        r = parse(text, previous, last_topic)
        base = tag[:2].lower()
        if base == "en":
            own = sum(w in _EN_WORDS for w in words) + 0.5 * sum(w in STRONG_HI for w in words)
            foreign = 0
        else:
            known = _HI_WORDS if base == "hi" else _GU_WORDS
            own = sum(w in known for w in words)
            if (base == "gu") != (previous == "gu") and not any(w in known - _SHARED_HI - _SHARED_GU for w in words):
                own = 0  # only shared words: no reason to change the language
            foreign = sum(w in _FOREIGN.get(base, ()) for w in words)
        understood = r.confidence if r.intent != "unknown" else 0.0
        if r.flags:
            understood = max(understood, 0.9)
        same = {"hinglish": ("hi", "en"), "hi": ("hi",), "gu": ("gu",), "raj": ("hi",), "en": ("en",)}.get(previous, ())
        score = understood + 1.5 * (own - foreign) / len(words) + (0.3 if len(words) <= 2 else 0.12) * (base in same)
        if score > best_score:
            best, best_score = i, score
    return best
