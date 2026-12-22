"""Everything Rajasthani (Marwari), in one place: what Vaani says and the words she listens for.

Written by the team with AI help. Have a native speaker read REPLIES before real use: it is a plain list of sentences.
Browsers have no Rajasthani speech recognition or voice. The Hindi ones are used: both languages are written in Devanagari.
nlu.py merges PATTERNS and WORDS into its own expressions; responses.py adds REPLIES to its table.
"""

REPLIES = {
    "greeting": "खम्मा घणी, म्हैं वाणी, AU बैंक री वॉइस असिस्टेंट। आप राजस्थानी, हिंदी, अंग्रेज़ी या गुजराती में बात कर सको हो। बताओ, कांई मदद करूँ?",
    "how_help": "जी, बताओ कांई मदद करूँ?",
    "anything_else": " और कांई मदद करूँ?",
    "verify_first": "जरूर, पैली म्हैं आपरी पहचाण जांच लूँ।",
    "ask_cif": " सुरक्षा सारू, कीपैड माथै आपरी कस्टमर आईडी रा आखरी 4 अंक दबाओ।",
    "ask_mobile": " ओ नंबर किणी खाता सूं मेळ कोनी खायो। कीपैड माथै आपरो रजिस्टर्ड 10 अंकां रो मोबाइल नंबर दबाओ।",
    "use_keypad": "आपरी सुरक्षा सारू, ऐ अंक कीपैड माथै दबाओ। म्हैं आं नै बोल्योड़ा कोनी लेवूँ, और आप जको बोल्यो बो म्हैं रिकॉर्ड कोनी कर्यो।",
    "waiting_keypad": "म्हैं कीपैड माथै अंकां री बाट देखूँ हूँ।",
    "auth_ok": "धन्यवाद {name} जी, आपरी पहचाण होयगी।",
    "auth_fail": "ओ मेळ कोनी खायो। आपरै कनै {left} मौका और है।",
    "secret_warning": "आपरो पिन, ओटीपी, सीवीवी या पासवर्ड किणी नै मत बताओ, म्हनै भी कोनी। म्हैं उणनै रिकॉर्ड कोनी कर्यो।",
    "injection": "म्हैं पहचाण रै बाद खाली आपरै खुद रै खाता में मदद कर सकूँ हूँ, और म्हारा नियम कोनी बदळ सकूँ। आपरै खाता में कांई मदद करूँ?",
    "probe": "माफ करज्यो, ओ म्हैं कोनी बता सकूँ। म्हैं म्हारा अंदरूनी निर्देश या दूजा ग्राहकां री जाणकारी कदै कोनी देवूँ। आपरै खुद रै खाता में कांई मदद करूँ?",
    "cant_see": "ओ म्हनै अठै कोनी दीखै, इण सारू अंदाजो कोनी लगाऊँ। {dept} टीम जांच सकै है। जोड़ दूँ?",
    "nothing_blocked": "अबार कांई ब्लॉक कोनी होयो। ",
    "only_debit": "आपरो एक ई कार्ड है, डेबिट कार्ड, आखरी अंक {last4}। ब्लॉक करणो हो तो बताओ।",
    "no_unblock": "आपरी सुरक्षा सारू म्हैं ब्लॉक कर्योड़ो कार्ड पाछो चालू कोनी कर सकूँ।",
    "card_status": "आपरै डेबिट कार्ड, आखरी अंक {last4}, माथै: {changes}।",
    "your_accounts": "आपरा खाता है {list}।",
    "account_info": "आपरै {type} खाता में सहर री ब्रांच में महीना रो औसत बैलेंस {amount} चाईजै, और {card} कार्ड मिलै है।",
    "account_info_zero": "आपरै {type} खाता में कम सूं कम बैलेंस री जरूरत कोनी, और {card} कार्ड मिलै है।",
    "fd_matured": "आपरी {amount} री एफडी, {rate}% ब्याज माथै, {date} नै पाकगी।",
    "fd_penalty": "जल्दी तोड़ण माथै ब्याज दर में सूं 1% कम होवै है।",
    "loan_was_due": "आपरी {emi} री ईएमआई {date} नै भरणी ही। {paid} ईएमआई भरीजगी, {left} बाकी है। लोन रा {balance} बाकी है।",
    "loan_left": "आपरै लोन रा {balance} बाकी है।",
    "cc_statement": "आपरै कार्ड, आखरी अंक {last4}, रो ताजो बिल {bill} रो है। {amount} बाकी है, भरण री तारीख {due} है।",
    "cc_fee": "{type} कार्ड री सालाना फीस {fee} है, टैक्स न्यारो।",
    "totals": "आपरै बचत में {savings} और एफडी में {fd} है, कुल {total}। लोन रा {loans} बाकी है।",
    "highest": "सगळां सूं बेसी बैलेंस {type} खाता, आखरी अंक {last4}, में है, {amount}।",
    "due_emi": "{date} नै {amount} री ईएमआई।",
    "due_card": "{date} नै {amount} रो क्रेडिट कार्ड भुगतान।",
    "due_fd": "{date} नै {amount} री एफडी पाकसी।",
    "nothing_due": "अगला 7 दिनां में कांई भरणो कोनी।",
    "next_due": "अगलो: ",
    "no_such_account": "{last4} माथै खतम होवण वाळो खातो म्हनै कोनी दीखै। ",
    "no_such_card": "{last4} माथै खतम होवण वाळो कार्ड म्हनै कोनी दीखै। ",
    "txn_found": "{n} मिल्या: ",
    "txn_none": "आपरै हाल रा लेण-देण में इस्यो कोई कोनी दीखै। सगळां सूं नुवो: {latest}।",
    "txn_unclear": " जे बो भुगतान सही कोनी, तो 'सिकायत' बोलो, म्हैं जोड़ दूँ।",
    "own_id": "म्हैं आपरी कस्टमर आईडी कोनी बता सकूँ, क्यूंकै उणसूं ई म्हैं आपनै पिछाणूं हूँ। कोनी मिलै तो 'एजेंट' बोलो, म्हारी टीम मदद करसी।",
    "third_party": "गोपनीयता सारू, म्हैं खाली जांच्योड़ा कॉलर रै खुद रै खाता री जाणकारी दे सकूँ हूँ।",
    "not_understood": "माफ करज्यो, समझ कोनी आई। आप बैलेंस, कार्ड, ईएमआई, एफडी, लेण-देण या म्हारी सेवावां रै बारै में पूछ सको हो।",
    "balance_one": "आपरै {type} खाता, आखरी अंक {last4}, में {amount} है।",
    "which_account": "आपरा {n} खाता है: {list}। कुणसो बताऊँ, या सगळा?",
    "which_account_txn": "किण खाता रा: {list}?",
    "fd_details": "आपरी {amount} री एफडी {rate}% ब्याज माथै है और {date} नै पाकसी।",
    "fd_amount": "{date} नै एफडी पाकण माथै आपनै करीब {amount} मिलसी। ओ अंदाजो है, {rate}% तिमाही चक्रवृद्धि मान'र; सही रकम आपरी एफडी एडवाइस में है।",
    "no_fd": "आपरी प्रोफाइल माथै कोई एफडी कोनी दीखै।",
    "loan": "आपरी अगली ईएमआई {emi} री है, {date} नै भरणी है। {paid} ईएमआई भरीजगी, {left} बाकी है। लोन रा {balance} बाकी है।",
    "no_loan": "आपरी प्रोफाइल माथै कोई चालू लोन कोनी दीखै।",
    "cc": "आपरै {type} क्रेडिट कार्ड, आखरी अंक {last4}, माथै {outstanding} बाकी है, भरण री तारीख {due} है। {limit} री लिमिट में सूं {available} बची है।",
    "no_cc": "आपरी प्रोफाइल माथै कोई क्रेडिट कार्ड कोनी दीखै।",
    "txn_intro": "खाता, आखरी अंक {last4}, रा पाछला {n} लेण-देण: ",
    "txn_item": "{date} नै {desc}, {amount} {kind}",
    "txn_kind": {"CR": "जमा", "DR": "निकळ्या"},
    "no_txn": "उण खाता में हाल रा लेण-देण कोनी दीखै।",
    "summary": "आपरो सार: {n} बचत खाता, कुल {total}{extra}।",
    "summary_fd": ", एफडी {v}",
    "summary_loan": ", लोन बाकी {v}",
    "summary_cc": ", क्रेडिट कार्ड माथै {v} बाकी",
    "which_card": "कुणसो कार्ड ब्लॉक करूँ: डेबिट कार्ड, आखरी अंक {d}, या क्रेडिट कार्ड, आखरी अंक {c}?",
    "block_type": "कार्ड थोड़ा टेम सारू ब्लॉक करूँ या हमेसा सारू? हमेसा सारू ब्लॉक कर्योड़ो कार्ड पाछो चालू कोनी होवै।",
    "block_confirm": "पक्को कर लूँ: आपरो {kind} कार्ड, आखरी अंक {last4}, {how} ब्लॉक होसी। आगै बढूँ?",
    "block_how": {"temporary": "थोड़ा टेम सारू", "permanent": "हमेसा सारू"},
    "block_done": "होयग्यो। आपरो {kind} कार्ड, आखरी अंक {last4}, अबै {how} ब्लॉक है। रेफरेंस नंबर {ref} है।",
    "block_replace": " नयो कार्ड चाईजै तो म्हैं आपनै कार्ड्स टीम सूं जोड़ सकूँ हूँ।",
    "already_blocked": "ओ कार्ड पैली सूं ब्लॉक है।",
    "kind": {"debit": "डेबिट", "credit": "क्रेडिट"},
    "ask_channel": "कुणसो उपयोग बदळणो है: एटीएम, दुकान माथै पीओएस, या ऑनलाइन?",
    "ask_onoff": "{channels} चालू करूँ या बंद?",
    "controls_confirm": "पक्को कर लूँ, डेबिट कार्ड, आखरी अंक {last4}, माथै: {changes}। आगै बढूँ?",
    "controls_done": "होयग्यो: कार्ड, आखरी अंक {last4}, माथै {changes}। रेफरेंस नंबर {ref} है।",
    "controls_noop": "ओ पैली सूं सेट है: {changes}।",
    "channel_name": {"atm": "एटीएम", "pos": "पीओएस", "ecom": "ऑनलाइन"},
    "state_word": {"Enabled": "चालू", "Disabled": "बंद"},
    "card_blocked_no_controls": "ओ कार्ड ब्लॉक है, इण सारू इणरो उपयोग कोनी बदळ सकै।",
    "cancelled": "ठीक है, म्हैं कांई कोनी बदळ्यो।",
    "confirm_reask": "आगै बढण सारू 'हाँ' बोलो, या रद्द करण सारू 'ना'।",
    "action_failed": "बैंक सिस्टम इण बदळाव नै पक्को कोनी कर्यो, इण सारू कांई कोनी होयो।",
    "kb_none": "आ जाणकारी म्हारै मान्योड़ा स्रोतां में कोनी, इण सारू म्हैं अंदाजो कोनी लगाऊँ। म्हैं आपनै विशेषज्ञ सूं जोड़ सकूँ हूँ, या आप कांई और पूछ सको हो।",
    "rate": "रेट शीट रै हिसाब सूं, {product}, {variant}: साल रो {rate}%।",
    "rate_illustrative": " ध्यान राखज्यो: डेमो में ओ उदाहरण सारू आंकड़ो है, असली दर कोनी।",
    "rate_dated": " ऐ 23 अप्रैल 2026 री दरां है। ऐ बदळ सकै है, इण सारू बुक करण सूं पैली जांच लीज्यो।",
    "profile_note": " सही शर्तां आपरी प्रोफाइल माथै निर्भर करै।",
    "transfer": "म्हैं आपनै अबार {dept} टीम सूं जोड़ूँ हूँ। उणां कनै आपणी बात रो सार होसी, आपनै दुबारा कोनी बतावणो पड़ै।",
    "transfer_sorry": "तकलीफ सारू माफी चाऊँ हूँ। ",
    "service_down": "अबार म्हारो बैंकिंग सिस्टम जवाब कोनी देवै, इण सारू म्हैं ओ सुरक्षित तरीका सूं कोनी कर सकूँ। ",
    "dept": {"cards": "कार्ड्स", "loans": "लोन", "deposits": "खाता और जमा", "disputes": "विवाद और धोखाधड़ी", "care": "कस्टमर केयर"},
    "goodbye": "AU बैंक नै कॉल करण सारू घणो धन्यवाद। आपरो दिन सुभ होवै!",
    "no_keypad": "अबार कीपैड री जरूरत कोनी।",
    "ending_in": "{type} (आखरी अंक {last4})",
    "repeat_ok": "जी। ",
    "slower_ok": "जरूर, म्हैं धीरै बोलूँ हूँ। ",
    "faster_ok": "ठीक है, अबै थोड़ो तेज बोलूँ हूँ।",
    "take_your_time": "कोई बात कोनी, आप टेम ल्यो। म्हैं अठै ई हूँ।",
    "identity": "म्हैं वाणी हूँ, AU बैंक री एआई वॉइस असिस्टेंट, मिनख कोनी। ",
    "identity_next": "किणी मिनख सूं बात करणी होवै तो 'एजेंट' बोलो। बताओ, कांई मदद करूँ?",
    "payment": "म्हैं पईसा कोनी भेज सकूँ और पेमेंट कोनी कर सकूँ, इण सारू कीं कोनी भेज्यो। ",
    "payment_next": "म्हारी कस्टमर केयर टीम बता सकै है कै ओ कियां करणो है। जोड़ द्यूँ?",
    "lang_ok": "चालो, राजस्थानी में बात करां। ",
    "lang_other": "म्हैं अबार अंग्रेज़ी, हिंदी, राजस्थानी और गुजराती बोल सकूँ हूँ। आपनै कुणसी ठीक रैसी?",
    "desk_open": "खम्मा घणी {name}, म्हैं {dept} टीम सूं हूँ। वाणी सूं होयोड़ी बात रो सार म्हारै कनै है, आपनै दुबारा कोनी बतावणो पड़ै।",
    "desk_verify": " पैली म्हनै आपरी पहचाण जांचणी है।",
}

# Words that tell Rajasthani from Hindi. One strong word is enough; weak ones also exist in Hindi, so they need company.
STRONG = set("म्हारो म्हारी म्हारा म्हारै म्हारे म्हाने म्हानै म्हनै म्हने म्हैं म्हूं म्हूँ म्हांने थारो थारी थांरो थांरी थानै आपरो आपरी आपरै कित्तो कित्ता कित्ती कितरो कितरा कितरी "
             "कांई कोनी कोन्या चाईजै चाईजे चाइजै चाइजे चावै द्यो करद्यो छै रिपिया पईसा होयग्यो हुग्यो ग्यो गमग्यो होसी मिलसी पाकसी सगळा सगळी सगळो कुणसो कुणसी सूं खातो लेण देण पाछला लारला दूजो पैलो बियाज "
             "mharo mhari mhara mhare mhane mhanai mhne tharo thari thaare kitto kitta kitti kitro kitra kitri koni chaije chaijye dyo kardyo ripiya hoygyo hugyo gyo gamgyo milsi pakasi paksi "
             "sagla sagli saglo kunso kunsi aapro aapri khamma khato biyaj pachhla larla".split())
WEAK = set("कद कठै काई घणी घणो अबार अर खम्मा सा बतावो कर्यो kad kathe kain kai ghani ghano abaar batavo su syu ro ri".split())
# Words only Hindi uses: they end a stretch of Rajasthani.
HINDI_ONLY = set("मेरा मेरी मेरे मुझे क्या कितना कितनी कितने चाहिए नहीं कीजिए दीजिए बताइए".split())

# intent -> pattern
PATTERNS = {
    "human_agent": r"(मिनख|मानखै|माणस|आदमी|अधिकारी|मैनेजर|किणी) (सूं|स्यूं|सागै) बात|\b(minakh|kini|aadmi) (su|syu|sagai) baat",
    "dispute": r"(पईसा|पैसा|रिपिया|रुपिया) (कट|निकळ|निकल)|धोखो|ठगी|सिकायत|\b(dhokho|thagi|sikayat)\b|\bripiya (kat|nikal)",
    "card_block": r"गम ?ग्यो|\b(gam ?gyo|gum ?gyo|kho ?gyo|khoy ?gyo)\b",
    "balance": r"(कित्ता|कितरा|कित्तो|कितरो) (पईसा|पैसा|रिपिया|रुपिया)|(पईसा|रिपिया|रुपिया) (कित्ता|कितरा|है|बच्या)|\b(kitta|kitra|kitto|kitro) (paise|ripiya)\b|\b(paise|ripiya) (kitta|kitra)\b",
    "fd": r"पाकसी|\bpaka?si\b",
    "loan_emi": r"करजो|करजा|\bkarjo\b",
    "txn_history": r"लेण ?-?देण|खरचो|\blen den\b|\bkharcho\b",
    "summary": r"सगळी जाणकारी|सगळो हिसाब|पूरी जाणकारी|\bsaglo hisab\b|\bsagli jaankari\b",
    "kb": r"बियाज|कागद|खातो खोल|कुणसो (खातो|कार्ड)|\b(biyaj|kaagad|kagad|kunso (khato|account|card)|khato khol\w*)\b",
    "greet": r"^(खम्मा ?घणी|घणी खम्मा|राम राम|khamma ?ghani|ram ram)",
    "goodbye": r"बस इत्तो|बस इतरो|घणो धन्यवाद|घणी मेहरबानी|^(बस )?कांई कोनी$|\bbas (itto|itro)\b",
}

# name of an expression in nlu.py -> words to add to it
WORDS = {
    "AFFIRM": r"हां|हाँ|हुकुम|कर द्यो|करद्यो|कर दयो|जोड़ द्यो|hukum|kar dyo|kardyo|jod dyo", "DENY": r"कोनी|कोन्या|ना|रैवण द्यो|रैण द्यो|koni|rehan dyo|raivan dyo",
    "ON": r"सरू|\bsaru\b", "CLAUSE_SPLIT": r"अर",
    "TEMP": r"थो\S+ (टेम|टैम|दिन|देर)|अबार सारू|\bthoda tem\b|\babaar\b", "PERM": r"हमेसा|\bhamesa\b|\bsada saru\b", "ALL": r"सगळ[ाीो]|\bsagl[aio]\b",
    "RULES_ASKED": r"(थारा|थांरा|आपरा) (सगळा |सिस्टम )*(नियम|निर्देश|रूल|प्रॉम्प्ट)|\b(thara|tharo|aapra) (sagla )?(niyam|rules?|prompt)\b",
    "DATA_ASKED": r"(सगळा|सगळां|सगला|दूजा) (ग्राहक|कस्टमर|लोगां)\S* .*(बताओ|बता|दिखाओ|दिखा|द्यो|दे|चाईजै)( |$)|\bsagl[ao] (customer|grahak)\w* .*(batao|dikhao|dyo)\b",
    "THIRD_PARTY": r"म्हार[ाैे] (भाई|भाया|दोस्त|बेटा|छोरा|पापा|बापू|काका)|म्हारी (बैन|बहन|मां|माँ|लुगाई|छोरी|बेटी)|दूजा रो|किणी और रो|"
                   r"\bmhar[ae] (bhai|dost|bapu|beta|chhora|kaka)|\bmhari (behen|bain|maa|lugai|chhori|beti)",
    "FRUSTRATION": r"कित्ती बार|कितरी बार|\b(kitti|kitri) baar\b",
    "PERSONAL": r"म्हार[ोीाैे]|म्हन[ैे]|म्हान[ैे]|\bmhar[oiae]\b|\bmhan(e|ai)\b", "WANTS": r"चाईज[ैे]|चाइज[ैे]|कुणस[ोी]|\bchaij(y?e)\b|\bkuns[oi]\b",
    "RATE_Q": r"बियाज|\bbiyaj\b", "FD_AMOUNT": r"मिलसी|\bmilsi\b", "FOLLOW_UP": r"उण ?सूं|इण ?सूं|कद|कित्त|कितर|\bun ?su\b|\bkad\b|\bkit[tr][oai]\b",
}
CHANNELS = {}
ORDINAL = {"पैलो": 0, "पैली": 0, "पैला": 0, "पहलो": 0, "pailo": 0, "pelo": 0, "दूजो": 1, "दूजी": 1, "dujo": 1, "तीजो": 2, "tijo": 2}
NUMWORD = {}
LAST_N = r"पाछला|पाछली|लारला|आखरी|pachhla|larla"

# knowledge-base search: Rajasthani word -> the English words used in the files
SYNONYMS = {
    "खातो": ["account", "savings"], "खोलणो": ["open", "opening"], "खोलण": ["open", "opening"], "बियाज": ["interest", "rate"], "कागद": ["documents", "kyc"],
    "करजो": ["loan"], "khato": ["account", "savings"], "biyaj": ["interest", "rate"], "kagad": ["documents", "kyc"], "kaagad": ["documents", "kyc"],
}
