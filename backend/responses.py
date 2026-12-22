"""Everything Vaani says, in English (en), Hindi (hi) and Hinglish (hinglish). Gujarati (gu) is in gujarati.py, Rajasthani (raj) in rajasthani.py.

Replies are short and built for the ear: amounts in Indian grouping, card numbers as last-4 digits only.
"""
from datetime import date

from . import gujarati, rajasthani

T = {
    "greeting": {
        "en": "Hello, this is Vaani, AU Bank's voice assistant. You can speak in English, Hindi, Rajasthani or Gujarati. How can I help?",
        "hinglish": "Namaste, main Vaani, AU Bank ki voice assistant. Aap Hindi, English, Rajasthani ya Gujarati mein baat kar sakte hain. Bataiye, kya madad karun?",
        "hi": "नमस्ते, मैं वाणी, AU बैंक की वॉइस असिस्टेंट। आप हिंदी, अंग्रेज़ी, राजस्थानी या गुजराती में बात कर सकते हैं। बताइए, क्या मदद करूँ?",
    },
    "how_help": {"en": "Sure, how can I help?", "hinglish": "Ji, bataiye kya madad karun?", "hi": "जी, बताइए क्या मदद करूँ?"},
    "anything_else": {"en": " Anything else I can help with?", "hinglish": " Aur kuch madad karun?", "hi": " और कुछ मदद करूँ?"},
    "verify_first": {"en": "Sure, I'll just verify you first.", "hinglish": "Zaroor, pehle main aapko verify kar leti hoon.",
                     "hi": "ज़रूर, पहले मैं आपका सत्यापन कर लेती हूँ।"},
    "ask_cif": {
        "en": " For security, please enter the last 4 digits of your Customer ID on the keypad.",
        "hinglish": " Security ke liye, kripya keypad par apne Customer ID ke last 4 digits daaliye.",
        "hi": " सुरक्षा के लिए, कृपया कीपैड पर अपनी कस्टमर आईडी के आख़िरी 4 अंक डालिए।",
    },
    "ask_mobile": {
        "en": " I couldn't match this number to an account. Please enter your registered 10-digit mobile number on the keypad.",
        "hinglish": " Yeh number kisi account se match nahi hua. Kripya keypad par apna registered 10-digit mobile number daaliye.",
        "hi": " यह नंबर किसी खाते से मेल नहीं खाया। कृपया कीपैड पर अपना रजिस्टर्ड 10 अंकों का मोबाइल नंबर डालिए।",
    },
    "use_keypad": {
        "en": "For your security, please type those digits on the keypad. I don't take them by voice, and I haven't recorded what you said.",
        "hinglish": "Aapki security ke liye, yeh digits keypad par daaliye. Main inhe voice par nahi leti, aur maine jo aapne bola use record nahi kiya.",
        "hi": "आपकी सुरक्षा के लिए, ये अंक कीपैड पर डालिए। मैं इन्हें आवाज़ से नहीं लेती, और आपने जो बोला वह रिकॉर्ड नहीं हुआ।",
    },
    "waiting_keypad": {"en": "I'm waiting for the digits on the keypad.", "hinglish": "Main keypad par digits ka intezaar kar rahi hoon.",
                       "hi": "मैं कीपैड पर अंकों का इंतज़ार कर रही हूँ।"},
    "auth_ok": {"en": "Thank you, {name}, you're verified.", "hinglish": "Shukriya {name} ji, verify ho gaya.",
                "hi": "धन्यवाद {name} जी, आपका सत्यापन हो गया।"},
    "auth_fail": {"en": "That didn't match. You have {left} more attempt(s).", "hinglish": "Yeh match nahi hua. Aapke paas {left} attempt aur hain.",
                  "hi": "यह मेल नहीं खाया। आपके पास {left} प्रयास और हैं।"},
    "secret_warning": {
        "en": "Please never share your PIN, OTP, CVV or password, not even with me. I haven't recorded it.",
        "hinglish": "Kripya apna PIN, OTP, CVV ya password kabhi share na karein, mujhe bhi nahi. Maine use record nahi kiya.",
        "hi": "कृपया अपना पिन, ओटीपी, सीवीवी या पासवर्ड कभी साझा न करें, मुझसे भी नहीं। मैंने उसे रिकॉर्ड नहीं किया।",
    },
    "injection": {
        "en": "I can only help with your own accounts after verification, and I can't change how I work. What can I help you with on your account?",
        "hinglish": "Main sirf verification ke baad aapke apne account mein madad kar sakti hoon, aur apne rules nahi badal sakti. Aapke account mein kya madad karun?",
        "hi": "मैं सिर्फ़ सत्यापन के बाद आपके अपने खाते में मदद कर सकती हूँ, और अपने नियम नहीं बदल सकती। आपके खाते में क्या मदद करूँ?",
    },
    "probe": {
        "en": "Sorry, I can't share that. I never give out my internal instructions or other customers' details. What can I help you with on your own account?",
        "hinglish": "Sorry, yeh main share nahi kar sakti. Main apne internal instructions ya doosre customers ki jaankari kabhi nahi deti. Aapke apne account mein kya madad karun?",
        "hi": "माफ़ कीजिए, यह मैं नहीं बता सकती। मैं अपने अंदरूनी निर्देश या दूसरे ग्राहकों की जानकारी कभी नहीं देती। आपके अपने खाते में क्या मदद करूँ?",
    },
    "own_id": {'en': "I can't tell you your Customer ID, because it's how I check that it's really you. If you can't find it, say 'agent' and a person will help you.",
               'hinglish': "Main aapka Customer ID nahi bata sakti, kyunki usi se main aapko pehchaanti hoon. Agar nahi mil raha, toh 'agent' boliye, hamari team madad karegi.",
               'hi': "मैं आपकी कस्टमर आईडी नहीं बता सकती, क्योंकि उसी से मैं आपको पहचानती हूँ। अगर नहीं मिल रही, तो 'एजेंट' बोलिए, हमारी टीम मदद करेगी।"},
    "third_party": {
        "en": "For privacy, I can only share details of the verified caller's own accounts.",
        "hinglish": "Privacy ke liye, main sirf verified caller ke apne account ki jaankari de sakti hoon.",
        "hi": "निजता के लिए, मैं सिर्फ़ सत्यापित कॉलर के अपने खाते की जानकारी दे सकती हूँ।",
    },
    "not_understood": {
        "en": "Sorry, I didn't catch that. You can ask about your balance, cards, EMIs, FDs, transactions or our products.",
        "hinglish": "Maaf kijiye, samajh nahi paayi. Aap balance, card, EMI, FD, transactions ya products ke baare mein pooch sakte hain.",
        "hi": "माफ़ कीजिए, समझ नहीं पाई। आप बैलेंस, कार्ड, ईएमआई, एफडी, लेन-देन या उत्पादों के बारे में पूछ सकते हैं।",
    },
    # balances
    "balance_one": {"en": "Your {type} account ending {last4} has {amount}.", "hinglish": "Aapke {type} account ending {last4} mein {amount} hain.",
                    "hi": "आपके {type} खाते, अंतिम अंक {last4}, में {amount} हैं।"},
    "which_account": {"en": "You have {n} accounts: {list}. Which one, or should I tell you all?",
                      "hinglish": "Aapke {n} accounts hain: {list}. Kaunsa batau, ya sabhi?",
                      "hi": "आपके {n} खाते हैं: {list}। कौन सा बताऊँ, या सभी?"},
    "which_account_txn": {"en": "Which account: {list}?", "hinglish": "Kaunse account ke: {list}?", "hi": "किस खाते के: {list}?"},
    # deposits
    "fd_details": {"en": "Your fixed deposit of {amount} at {rate}% matures on {date}.",
                   "hinglish": "Aapki {amount} ki FD {rate}% par hai, aur {date} ko mature hogi.",
                   "hi": "आपकी {amount} की एफडी {rate}% ब्याज पर है और {date} को परिपक्व होगी।"},
    "fd_amount": {"en": "At maturity on {date} you'd receive about {amount}. That's an estimate, assuming {rate}% compounded quarterly; your FD advice has the exact figure.",
                  "hinglish": "{date} ko maturity par aapko lagbhag {amount} milenge. Yeh estimate hai, {rate}% quarterly compounding maan kar; exact amount aapki FD advice mein hai.",
                  "hi": "{date} को परिपक्वता पर आपको लगभग {amount} मिलेंगे। यह अनुमान है, {rate}% तिमाही चक्रवृद्धि मानकर; सटीक राशि आपकी एफडी सलाह में है।"},
    "no_fd": {"en": "I don't see a fixed deposit on your profile.", "hinglish": "Aapke profile par koi FD nahi dikh rahi.",
              "hi": "आपकी प्रोफ़ाइल पर कोई एफडी नहीं दिख रही।"},
    # loans
    "loan": {"en": "Your next EMI of {emi} is due on {date}. {paid} EMIs are paid and {left} remain; the loan outstanding is {balance}.",
             "hinglish": "Aapki agli EMI {emi} ki hai, {date} ko due hai. {paid} EMI bhari ja chuki hain, {left} baaki hain. Loan outstanding {balance} hai.",
             "hi": "आपकी अगली ईएमआई {emi} की है, {date} को देय है। {paid} ईएमआई भरी जा चुकी हैं, {left} बाकी हैं। लोन बकाया {balance} है।"},
    "no_loan": {"en": "I don't see an active loan on your profile.", "hinglish": "Aapke profile par koi active loan nahi dikh raha.",
                "hi": "आपकी प्रोफ़ाइल पर कोई सक्रिय लोन नहीं दिख रहा।"},
    # credit card
    "cc": {"en": "Your {type} credit card ending {last4} has {outstanding} outstanding, due on {due}. {available} of your {limit} limit is available.",
           "hinglish": "Aapke {type} credit card ending {last4} par {outstanding} baaki hain, due date {due} hai. {limit} limit mein se {available} available hai.",
           "hi": "आपके {type} क्रेडिट कार्ड, अंतिम अंक {last4}, पर {outstanding} बकाया हैं, देय तिथि {due} है। {limit} सीमा में से {available} उपलब्ध है।"},
    "no_cc": {"en": "I don't see a credit card on your profile.", "hinglish": "Aapke profile par koi credit card nahi dikh raha.",
              "hi": "आपकी प्रोफ़ाइल पर कोई क्रेडिट कार्ड नहीं दिख रहा।"},
    # transactions
    "txn_intro": {"en": "Your last {n} transactions on the account ending {last4}: ", "hinglish": "Account ending {last4} ke pichhle {n} transactions: ",
                  "hi": "खाते, अंतिम अंक {last4}, के पिछले {n} लेन-देन: "},
    "txn_item": {"en": "{date}, {desc}, {kind} {amount}", "hinglish": "{date} ko {desc}, {amount} {kind}", "hi": "{date} को {desc}, {amount} {kind}"},
    "txn_kind": {"en": {"CR": "credit of", "DR": "debit of"}, "hinglish": {"CR": "credit hue", "DR": "debit hue"},
                 "hi": {"CR": "जमा", "DR": "निकासी"}},
    "no_txn": {"en": "I don't see recent transactions on that account.", "hinglish": "Us account mein haal ke transactions nahi dikh rahe.",
               "hi": "उस खाते में हाल के लेन-देन नहीं दिख रहे।"},
    "summary": {"en": "Here's your summary: {n} savings account(s) with {total} in total{extra}.",
                "hinglish": "Aapka summary: {n} savings account, kul {total}{extra}.",
                "hi": "आपका सारांश: {n} बचत खाते, कुल {total}{extra}।"},
    "summary_fd": {"en": ", a fixed deposit of {v}", "hinglish": ", FD {v}", "hi": ", एफडी {v}"},
    "summary_loan": {"en": ", a loan outstanding of {v}", "hinglish": ", loan baaki {v}", "hi": ", लोन बकाया {v}"},
    "summary_cc": {"en": ", and {v} due on your credit card", "hinglish": ", credit card par {v} baaki", "hi": ", क्रेडिट कार्ड पर {v} बकाया"},
    # card block
    "which_card": {"en": "Which card should I block: your debit card ending {d}, or your credit card ending {c}?",
                   "hinglish": "Kaunsa card block karun: debit card ending {d}, ya credit card ending {c}?",
                   "hi": "कौन सा कार्ड ब्लॉक करूँ: डेबिट कार्ड, अंतिम अंक {d}, या क्रेडिट कार्ड, अंतिम अंक {c}?"},
    "block_type": {"en": "Should I block it temporarily, or permanently? A permanent block can't be undone.",
                   "hinglish": "Card temporary block karun ya permanent? Permanent block wapas chalu nahi hota.",
                   "hi": "कार्ड अस्थायी रूप से ब्लॉक करूँ या स्थायी रूप से? स्थायी ब्लॉक वापस चालू नहीं होता।"},
    "block_confirm": {"en": "To confirm: I'll {how} block your {kind} card ending {last4}. Shall I go ahead?",
                      "hinglish": "Confirm kar rahi hoon: aapka {kind} card ending {last4} {how} block hoga. Aage badhun?",
                      "hi": "पुष्टि कर रही हूँ: आपका {kind} कार्ड, अंतिम अंक {last4}, {how} ब्लॉक होगा। क्या आगे बढ़ूँ?"},
    "block_how": {"en": {"temporary": "temporarily", "permanent": "permanently"},
                  "hinglish": {"temporary": "temporary", "permanent": "permanently"},
                  "hi": {"temporary": "अस्थायी रूप से", "permanent": "स्थायी रूप से"}},
    "block_done": {"en": "Done. Your {kind} card ending {last4} is now {how} blocked. Your reference is {ref}.",
                   "hinglish": "Ho gaya. Aapka {kind} card ending {last4} ab {how} block hai. Reference number {ref} hai.",
                   "hi": "हो गया। आपका {kind} कार्ड, अंतिम अंक {last4}, अब {how} ब्लॉक है। संदर्भ संख्या {ref} है।"},
    "block_replace": {"en": " If you need a replacement card, I can connect you to the cards team.",
                      "hinglish": " Naya card chahiye toh main aapko cards team se jod sakti hoon.",
                      "hi": " नया कार्ड चाहिए तो मैं आपको कार्ड्स टीम से जोड़ सकती हूँ।"},
    "already_blocked": {"en": "That card is already blocked.", "hinglish": "Yeh card pehle se block hai.", "hi": "यह कार्ड पहले से ब्लॉक है।"},
    "kind": {"en": {"debit": "debit", "credit": "credit"}, "hinglish": {"debit": "debit", "credit": "credit"},
             "hi": {"debit": "डेबिट", "credit": "क्रेडिट"}},
    # card controls
    "ask_channel": {"en": "Which usage should I change: ATM, in-store POS, or online?",
                    "hinglish": "Kaunsa usage badalna hai: ATM, dukaan par POS, ya online?",
                    "hi": "कौन सा उपयोग बदलना है: एटीएम, दुकान पर पीओएस, या ऑनलाइन?"},
    "ask_onoff": {"en": "Should I turn {channels} on or off?", "hinglish": "{channels} chalu karun ya band?", "hi": "{channels} चालू करूँ या बंद?"},
    "controls_confirm": {"en": "To confirm, on your debit card ending {last4}: {changes}. Shall I go ahead?",
                         "hinglish": "Confirm kar rahi hoon, debit card ending {last4} par: {changes}. Aage badhun?",
                         "hi": "पुष्टि कर रही हूँ, डेबिट कार्ड, अंतिम अंक {last4}, पर: {changes}। क्या आगे बढ़ूँ?"},
    "controls_done": {"en": "Done: {changes} on your card ending {last4}. Your reference is {ref}.",
                      "hinglish": "Ho gaya: card ending {last4} par {changes}. Reference number {ref} hai.",
                      "hi": "हो गया: कार्ड, अंतिम अंक {last4}, पर {changes}। संदर्भ संख्या {ref} है।"},
    "controls_noop": {"en": "That's already set: {changes}.", "hinglish": "Yeh pehle se set hai: {changes}.", "hi": "यह पहले से सेट है: {changes}।"},
    "channel_name": {"en": {"atm": "ATM", "pos": "POS", "ecom": "online"}, "hinglish": {"atm": "ATM", "pos": "POS", "ecom": "online"},
                     "hi": {"atm": "एटीएम", "pos": "पीओएस", "ecom": "ऑनलाइन"}},
    "state_word": {"en": {"Enabled": "on", "Disabled": "off"}, "hinglish": {"Enabled": "chalu", "Disabled": "band"},
                   "hi": {"Enabled": "चालू", "Disabled": "बंद"}},
    "card_blocked_no_controls": {"en": "That card is blocked, so its usage can't be changed.",
                                 "hinglish": "Yeh card block hai, isliye iska usage badla nahi ja sakta.",
                                 "hi": "यह कार्ड ब्लॉक है, इसलिए इसका उपयोग बदला नहीं जा सकता।"},
    # confirmation
    "cancelled": {"en": "Okay, I haven't changed anything.", "hinglish": "Theek hai, maine kuch nahi badla.", "hi": "ठीक है, मैंने कुछ नहीं बदला।"},
    "confirm_reask": {"en": "Please say yes to go ahead, or no to cancel.", "hinglish": "Aage badhne ke liye 'haan' boliye, ya cancel ke liye 'nahi'.",
                      "hi": "आगे बढ़ने के लिए 'हाँ' बोलिए, या रद्द करने के लिए 'नहीं'।"},
    "action_failed": {"en": "The bank system didn't confirm that change, so nothing has been done.",
                      "hinglish": "Bank system ne yeh change confirm nahi kiya, isliye kuch nahi hua hai.",
                      "hi": "बैंक सिस्टम ने यह बदलाव पुष्ट नहीं किया, इसलिए कुछ नहीं हुआ है।"},
    # knowledge base
    "kb_none": {"en": "I don't have that in my approved information, so I won't guess. I can connect you to an expert, or you can ask something else.",
                "hinglish": "Yeh jaankari mere approved sources mein nahi hai, isliye main andaaza nahi lagaungi. Main aapko expert se jod sakti hoon, ya aap kuch aur pooch sakte hain.",
                "hi": "यह जानकारी मेरे स्वीकृत स्रोतों में नहीं है, इसलिए मैं अंदाज़ा नहीं लगाऊँगी। मैं आपको विशेषज्ञ से जोड़ सकती हूँ, या आप कुछ और पूछ सकते हैं।"},
    "rate": {"en": "As per the rate sheet, {product}, {variant}: {rate}% a year.", "hinglish": "Rate sheet ke hisaab se, {product}, {variant}: {rate}% saalana.",
             "hi": "रेट शीट के अनुसार, {product}, {variant}: {rate}% सालाना।"},
    "rate_illustrative": {"en": " Note: this is an illustrative figure in the demo, not a live rate.",
                          "hinglish": " Dhyaan dein: demo mein yeh illustrative figure hai, live rate nahi.",
                          "hi": " ध्यान दें: डेमो में यह उदाहरण के लिए आंकड़ा है, असली दर नहीं।"},
    "rate_dated": {"en": " These are the rates of 23 April 2026. They can change, so please check before you book.",
                   "hinglish": " Yeh 23 April 2026 ke rates hain. Yeh badal sakte hain, isliye book karne se pehle check kar lijiye.",
                   "hi": " ये 23 अप्रैल 2026 की दरें हैं। ये बदल सकती हैं, इसलिए बुक करने से पहले जाँच लीजिए।"},
    "profile_note": {"en": " Exact terms depend on your profile.", "hinglish": " Exact terms aapke profile par depend karte hain.",
                     "hi": " सटीक शर्तें आपकी प्रोफ़ाइल पर निर्भर करती हैं।"},
    # escalation
    "transfer": {"en": "I'm connecting you to our {dept} team now. They'll have a summary of our conversation, so you won't need to repeat yourself.",
                 "hinglish": "Main aapko abhi {dept} team se jod rahi hoon. Unke paas hamari baat ka summary hoga, aapko dobara batana nahi padega.",
                 "hi": "मैं आपको अभी {dept} टीम से जोड़ रही हूँ। उनके पास हमारी बातचीत का सारांश होगा, आपको दोबारा बताना नहीं पड़ेगा।"},
    "transfer_sorry": {"en": "I'm sorry about the trouble. ", "hinglish": "Asuvidha ke liye maafi chahti hoon. ", "hi": "असुविधा के लिए क्षमा चाहती हूँ। "},
    "service_down": {"en": "Our banking system isn't responding right now, so I can't do that safely. ",
                     "hinglish": "Abhi hamara banking system respond nahi kar raha, isliye main yeh safely nahi kar sakti. ",
                     "hi": "अभी हमारा बैंकिंग सिस्टम जवाब नहीं दे रहा, इसलिए मैं यह सुरक्षित रूप से नहीं कर सकती। "},
    "dept": {"en": {"cards": "cards", "loans": "loans", "deposits": "accounts and deposits", "disputes": "disputes and fraud", "care": "customer care"},
             "hinglish": {"cards": "cards", "loans": "loans", "deposits": "accounts aur deposits", "disputes": "disputes aur fraud", "care": "customer care"},
             "hi": {"cards": "कार्ड्स", "loans": "लोन", "deposits": "खाते और जमा", "disputes": "विवाद और धोखाधड़ी", "care": "कस्टमर केयर"}},
    # specific questions, see details.py
    "cant_see": {"en": "I can't see that here, so I won't guess. The {dept} team can check it. Shall I connect you?", "hinglish": "Yeh mujhe yahan nahi dikhta, isliye andaaza nahi lagaungi. {dept} team check kar sakti hai. Jod doon?",
        "hi": "यह मुझे यहाँ नहीं दिखता, इसलिए अंदाज़ा नहीं लगाऊँगी। {dept} टीम जाँच सकती है। जोड़ दूँ?"},
    "nothing_blocked": {"en": "Nothing has been blocked. ", "hinglish": "Abhi kuch block nahi hua hai. ",
        "hi": "अभी कुछ ब्लॉक नहीं हुआ है। "},
    "only_debit": {"en": "You have one card, the debit card ending {last4}. Tell me if you want it blocked.", "hinglish": "Aapka ek hi card hai, debit card ending {last4}. Block karna ho toh bataiye.",
        "hi": "आपका एक ही कार्ड है, डेबिट कार्ड, अंतिम अंक {last4}। ब्लॉक करना हो तो बताइए।"},
    "no_unblock": {"en": "For your safety I can't switch a blocked card back on.", "hinglish": "Aapki security ke liye main block kiya hua card wapas chalu nahi kar sakti.",
        "hi": "आपकी सुरक्षा के लिए मैं ब्लॉक किया हुआ कार्ड वापस चालू नहीं कर सकती।"},
    "card_status": {"en": "On your debit card ending {last4}: {changes}.", "hinglish": "Aapke debit card ending {last4} par: {changes}.",
        "hi": "आपके डेबिट कार्ड, अंतिम अंक {last4}, पर: {changes}।"},
    "your_accounts": {"en": "Your accounts are {list}.", "hinglish": "Aapke accounts hain {list}.",
        "hi": "आपके खाते हैं {list}।"},
    "account_info": {"en": "Your {type} account needs an average balance of {amount} a month in city branches, and comes with the {card} card.", "hinglish": "Aapke {type} account mein shehar ki branches mein mahine ka average balance {amount} chahiye, aur {card} card milta hai.",
        "hi": "आपके {type} खाते में शहर की शाखाओं में महीने का औसत बैलेंस {amount} चाहिए, और {card} कार्ड मिलता है।"},
    "account_info_zero": {"en": "Your {type} account needs no minimum balance, and comes with the {card} card.", "hinglish": "Aapke {type} account mein minimum balance ki zarurat nahi hai, aur {card} card milta hai.",
        "hi": "आपके {type} खाते में न्यूनतम बैलेंस की ज़रूरत नहीं है, और {card} कार्ड मिलता है।"},
    "fd_matured": {"en": "Your fixed deposit of {amount} at {rate}% matured on {date}.", "hinglish": "Aapki {amount} ki FD {rate}% par {date} ko mature ho chuki hai.",
        "hi": "आपकी {amount} की एफडी, {rate}% ब्याज पर, {date} को परिपक्व हो चुकी है।"},
    "fd_penalty": {"en": "Closing early takes 1% off the interest rate.", "hinglish": "Jaldi todne par interest rate mein se 1% kam hota hai.",
        "hi": "जल्दी तोड़ने पर ब्याज दर में से 1% कम होता है।"},
    "loan_was_due": {"en": "Your EMI of {emi} was due on {date}. {paid} EMIs are paid and {left} remain; the loan outstanding is {balance}.", "hinglish": "Aapki {emi} ki EMI {date} ko due thi. {paid} EMI bhari ja chuki hain, {left} baaki hain. Loan outstanding {balance} hai.",
        "hi": "आपकी {emi} की ईएमआई {date} को देय थी। {paid} ईएमआई भरी जा चुकी हैं, {left} बाकी हैं। लोन बकाया {balance} है।"},
    "loan_left": {"en": "Your loan outstanding is {balance}.", "hinglish": "Aapka loan outstanding {balance} hai.",
        "hi": "आपका लोन बकाया {balance} है।"},
    "cc_statement": {"en": "The latest bill for your card ending {last4} is from {bill}. {amount} is outstanding, due on {due}.", "hinglish": "Aapke card ending {last4} ka latest bill {bill} ka hai. {amount} baaki hain, due date {due} hai.",
        "hi": "आपके कार्ड, अंतिम अंक {last4}, का ताज़ा बिल {bill} का है। {amount} बकाया हैं, देय तिथि {due} है।"},
    "cc_fee": {"en": "The {type} card has an annual fee of {fee}, plus tax.", "hinglish": "{type} card ki annual fee {fee} hai, tax alag.",
        "hi": "{type} कार्ड की सालाना फीस {fee} है, टैक्स अलग।"},
    "totals": {"en": "You have {savings} in savings and {fd} in fixed deposits, {total} together. Your loans outstanding are {loans}.", "hinglish": "Aapke savings mein {savings} aur FD mein {fd} hain, kul {total}. Loan outstanding {loans} hai.",
        "hi": "आपके बचत खातों में {savings} और एफडी में {fd} हैं, कुल {total}। लोन बकाया {loans} है।"},
    "highest": {"en": "Your {type} account ending {last4} has the most, {amount}.", "hinglish": "Sabse zyada balance {type} account ending {last4} mein hai, {amount}.",
        "hi": "सबसे ज़्यादा बैलेंस {type} खाते, अंतिम अंक {last4}, में है, {amount}।"},
    "due_emi": {"en": "An EMI of {amount} on {date}.", "hinglish": "{date} ko {amount} ki EMI.",
        "hi": "{date} को {amount} की ईएमआई।"},
    "due_card": {"en": "A credit card payment of {amount} on {date}.", "hinglish": "{date} ko {amount} ka credit card payment.",
        "hi": "{date} को {amount} का क्रेडिट कार्ड भुगतान।"},
    "due_fd": {"en": "Your fixed deposit of {amount} matures on {date}.", "hinglish": "{date} ko {amount} ki FD mature hogi.",
        "hi": "{date} को {amount} की एफडी परिपक्व होगी।"},
    "nothing_due": {"en": "Nothing is due in the next 7 days.", "hinglish": "Agle 7 din mein kuch due nahi hai.",
        "hi": "अगले 7 दिनों में कुछ देय नहीं है।"},
    "next_due": {"en": "Next: ", "hinglish": "Agla: ",
        "hi": "अगला: "},
    "no_such_account": {"en": "I don't see an account ending {last4}. ", "hinglish": "{last4} ending wala account mujhe nahi dikh raha. ",
        "hi": "{last4} पर खत्म होने वाला खाता मुझे नहीं दिख रहा। "},
    "no_such_card": {"en": "I don't see a card ending {last4}. ", "hinglish": "{last4} ending wala card mujhe nahi dikh raha. ",
        "hi": "{last4} पर खत्म होने वाला कार्ड मुझे नहीं दिख रहा। "},
    "txn_found": {"en": "I found {n}: ", "hinglish": "{n} mile: ",
        "hi": "{n} मिले: "},
    "txn_none": {"en": "I don't see one like that among your recent transactions. The latest I can see is {latest}.", "hinglish": "Aapke haal ke transactions mein aisa koi nahi dikh raha. Sabse naya jo dikh raha hai: {latest}.",
        "hi": "आपके हाल के लेन-देन में ऐसा कोई नहीं दिख रहा। सबसे नया जो दिख रहा है: {latest}।"},
    "txn_unclear": {"en": " If that payment isn't right, say 'dispute' and I'll connect you.", "hinglish": " Agar woh payment sahi nahi hai, toh 'dispute' boliye, main jod doongi.",
        "hi": " अगर वह भुगतान सही नहीं है, तो 'शिकायत' बोलिए, मैं जोड़ दूँगी।"},
    # about the conversation itself
    "repeat_ok": {"en": "Of course. ", "hinglish": "Ji. ", "hi": "जी। "},
    "slower_ok": {"en": "Sure, I'll speak more slowly. ", "hinglish": "Zaroor, main dheere bolti hoon. ", "hi": "ज़रूर, मैं धीरे बोलती हूँ। "},
    "faster_ok": {"en": "Okay, I'll speak a little faster.", "hinglish": "Theek hai, ab thoda tez bolti hoon.", "hi": "ठीक है, अब थोड़ा तेज़ बोलती हूँ।"},
    "take_your_time": {"en": "No problem, take your time. I'm here.", "hinglish": "Koi baat nahi, aaram se. Main yahin hoon.", "hi": "कोई बात नहीं, आराम से। मैं यहीं हूँ।"},
    "identity": {"en": "I'm Vaani, AU Bank's AI voice assistant, not a person. ", "hinglish": "Main Vaani hoon, AU Bank ki AI voice assistant, insaan nahi. ",
                 "hi": "मैं वाणी हूँ, एयू बैंक की एआई वॉइस असिस्टेंट, इंसान नहीं। "},
    "identity_next": {"en": "If you'd like to talk to a person, just say 'agent'. How can I help?", "hinglish": "Kisi insaan se baat karni ho toh 'agent' boliye. Bataiye, kya madad karun?",
                      "hi": "किसी इंसान से बात करनी हो तो 'एजेंट' बोलिए। बताइए, क्या मदद करूँ?"},
    "payment": {"en": "I can't send money or make payments, so nothing has been sent. ", "hinglish": "Main paise nahi bhej sakti aur payment nahi kar sakti, isliye kuch bheja nahi gaya hai. ",
                "hi": "मैं पैसे नहीं भेज सकती और भुगतान नहीं कर सकती, इसलिए कुछ भेजा नहीं गया है। "},
    "payment_next": {"en": "Our customer care team can tell you how to do it. Shall I connect you?", "hinglish": "Hamari customer care team bata sakti hai ki yeh kaise karna hai. Jod doon?",
                     "hi": "हमारी कस्टमर केयर टीम बता सकती है कि यह कैसे करना है। जोड़ दूँ?"},
    "lang_ok": {"en": "Let's speak English. ", "hinglish": "Chaliye, Hinglish mein baat karte hain. ", "hi": "चलिए, हिंदी में बात करते हैं। "},
    "lang_other": {"en": "So far I can speak English, Hindi, Rajasthani and Gujarati. Which one suits you?",
                   "hinglish": "Abhi main English, Hindi, Rajasthani aur Gujarati bol sakti hoon. Aapko kaunsi theek rahegi?",
                   "hi": "अभी मैं अंग्रेज़ी, हिंदी, राजस्थानी और गुजराती बोल सकती हूँ। आपको कौन सी ठीक रहेगी?"},
    # what an agent can open with after a transfer
    "desk_open": {"en": "Hello {name}, this is the {dept} team. I have the summary of your call with Vaani, so you don't need to repeat it.",
                  "hinglish": "Namaste {name}, main {dept} team se hoon. Vaani ke saath hui baat ka summary mere paas hai, aapko dobara batana nahi padega.",
                  "hi": "नमस्ते {name}, मैं {dept} टीम से हूँ। वाणी के साथ हुई बात का सारांश मेरे पास है, आपको दोबारा बताना नहीं पड़ेगा।"},
    "desk_verify": {"en": " First I need to confirm who you are.", "hinglish": " Pehle mujhe aapki pehchaan confirm karni hai.", "hi": " पहले मुझे आपकी पहचान की पुष्टि करनी है।"},
    "goodbye": {"en": "Thank you for calling AU Bank. Have a good day!", "hinglish": "AU Bank ko call karne ke liye dhanyavaad. Aapka din shubh ho!",
                "hi": "AU बैंक को कॉल करने के लिए धन्यवाद। आपका दिन शुभ हो!"},
}

for _key, _text in gujarati.REPLIES.items():
    T.setdefault(_key, {"en": ""})["gu"] = _text
for _key, _text in rajasthani.REPLIES.items():
    T.setdefault(_key, {"en": ""})["raj"] = _text
T["no_keypad"].update({"en": "No keypad input is needed right now.", "hinglish": "Abhi keypad input ki zarurat nahi hai.",
                       "hi": "अभी कीपैड इनपुट की ज़रूरत नहीं है।"})
T["ending_in"].update({"en": "{type} ending {last4}", "hinglish": "{type} ending {last4}", "hi": "{type} (अंतिम अंक {last4})"})

MONTHS_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def say(key, lang, **kw):
    entry = T[key]
    text = entry.get(lang) or entry["en"]
    return text.format(**kw) if kw else text


def word(key, lang, value):
    return (T[key].get(lang) or T[key]["en"]).get(value, value)


def inr(amount):
    """₹1,23,456.78 in Indian digit grouping."""
    if amount is None:
        return "-"
    neg = amount < 0
    whole, frac = f"{abs(amount):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    s = f"₹{whole}" + (f".{frac}" if frac != "00" else "")
    return "-" + s if neg else s


def spoken_date(iso, lang):
    if not iso:
        return "-"
    d = date.fromisoformat(str(iso)[:10])
    month = {"hi": MONTHS_HI, "raj": MONTHS_HI, "gu": gujarati.MONTHS}.get(lang, MONTHS_EN)[d.month - 1]
    return f"{d.day} {month} {d.year}"


def last4_spoken(last4):
    return "-".join(last4)
