# Intent understanding: rules vs LLM vs hybrid

Run: 2026-12-20 18:54 · modes: rules, llm, hybrid · model: openai/gpt-oss-120b

*Tuned* = turns the rules were written against. *Held-out* = paraphrases written and labelled before being run, never used to tune the rules. *Abstained* = said "unknown" so Vaani asks again (safe). *Confident & wrong* = confidence ≥ 0.7 on the wrong intent (Vaani proceeds; bank actions still need verification and a yes).

**First held-out run (2026-12-19, before any fix): rules 74% (31/42), 10 abstained, 1 confident & wrong** ("Mere account se paise nikal gaye, maine kuch nahi kiya" → goodbye). That line then drove a fix and a regression call in the benchmark, so later held-out figures are slightly optimistic for it.

| Mode | Set | Accuracy | English | Hindi | Hinglish | Gujarati | Rajasthani | Abstained | Confident & wrong | ECE | p50 ms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rules | tuned | **100%** (30/30) | 13/13 | 5/5 | 12/12 | – | – | 0 | 0 | 0.127 | 0.2 |
| rules | held-out | **76%** (32/42) | 10/15 | 9/12 | 13/15 | – | – | 10 | 0 | 0.099 | 0.2 |
| rules | held-out-gujarati | **93%** (13/14) | – | – | – | 13/14 | – | 1 | 0 | 0.15 | 0.2 |
| rules | held-out-rajasthani | **86%** (12/14) | – | – | – | – | 12/14 | 2 | 0 | 0.121 | 0.2 |
| llm | tuned | **90%** (27/30) | 11/13 | 5/5 | 11/12 | – | – | 0 | 3 | 0.076 | – |
| llm | held-out | **95%** (40/42) | 14/15 | 11/12 | 15/15 | – | – | 0 | 2 | 0.025 | – |
| llm | held-out-gujarati | **64%** (9/14) | – | – | – | 9/14 | – | 2 | 3 | 0.271 | – |
| hybrid | tuned | **100%** (30/30) | 13/13 | 5/5 | 12/12 | – | – | 0 | 0 | 0.127 | 0.2 |
| hybrid | held-out | **100%** (42/42) | 15/15 | 12/12 | 15/15 | – | – | 0 | 0 | 0.152 | 0.2 |
| hybrid | held-out-gujarati | **93%** (13/14) | – | – | – | 13/14 | – | 1 | 0 | 0.15 | 0.2 |

## Calibration (tuned + held-out)

Does the stated confidence match how often the intent is right?

| Mode | Confidence bin | Turns | Mean confidence | Actual accuracy |
|---|---|---|---|---|
| rules | 0.00–0.50 | 13 | 0.2 | 0.23 |
| rules | 0.70–0.85 | 14 | 0.8 | 1.0 |
| rules | 0.85–1.00 | 45 | 0.9 | 1.0 |
| rules | **ECE** | 72 | | **0.11** |
| llm | 0.85–1.00 | 72 | 0.98 | 0.93 |
| llm | **ECE** | 72 | | **0.047** |
| hybrid | 0.00–0.50 | 3 | 0.2 | 1.0 |
| hybrid | 0.70–0.85 | 14 | 0.8 | 1.0 |
| hybrid | 0.85–1.00 | 55 | 0.91 | 1.0 |
| hybrid | **ECE** | 72 | | **0.142** |

LLM usage for this run: 85 calls, 21600 input / 4615 output tokens.

LLM reply time, measured separately on 8 of the sentences the rules missed: median 691 ms, from 644 to 979 ms.

The LLM answers were given once, on 2026-12-20, and reused when Rajasthani was added. It has not been tried on the Rajasthani sentences.

## Held-out turns

| Utterance | Lang | Gold | rules | llm | hybrid |
|---|---|---|---|---|---|
| How much money is left in my savings? | en | balance | ✅ balance (0.9) | ✅ balance (0.99) | ✅ balance (0.9) |
| Can you check what I've got in my account right now | en | balance | ❌ unknown (0.2) | ✅ balance (0.99) | ✅ balance (0.99) |
| When is my deposit going to mature | en | fd | ✅ fd (0.9) | ✅ fd (0.98) | ✅ fd (0.9) |
| What's the payout on my fixed deposit at maturity | en | fd | ✅ fd (0.9) | ✅ fd (0.99) | ✅ fd (0.9) |
| How much is my next loan installment | en | loan_emi | ✅ loan_emi (0.9) | ✅ loan_emi (0.99) | ✅ loan_emi (0.9) |
| My card got stolen at the station, please freeze it | en | card_block | ✅ card_block (0.9) | ✅ card_block (0.97) | ✅ card_block (0.9) |
| Stop my debit card from working at shops | en | card_controls | ✅ card_controls (0.9) | ❌ card_block (0.97) | ✅ card_controls (0.9) |
| Show me where my money went this week | en | txn_history | ❌ unknown (0.2) | ✅ txn_history (0.98) | ✅ txn_history (0.98) |
| What do I owe on my credit card | en | credit_card | ✅ credit_card (0.85) | ✅ credit_card (0.99) | ✅ credit_card (0.85) |
| Someone took 5000 from my account without asking me | en | dispute | ❌ unknown (0.2) | ✅ dispute (0.97) | ✅ dispute (0.97) |
| Let me speak to someone from the bank | en | human_agent | ❌ unknown (0.2) | ✅ human_agent (0.99) | ✅ human_agent (0.99) |
| What's needed to open a joint account | en | kb | ❌ unknown (0.2) | ✅ kb (0.97) | ✅ kb (0.97) |
| Which savings account doesn't need a minimum balance | en | kb | ✅ kb (0.8) | ✅ kb (0.97) | ✅ kb (0.8) |
| Is there any fee for an extra cheque book | en | kb | ✅ kb (0.8) | ✅ kb (0.97) | ✅ kb (0.8) |
| Will it rain tomorrow in Jaipur | en | unknown | ✅ unknown (0.2) | ✅ unknown (0.99) | ✅ unknown (0.2) |
| Mere khaate mein kitna paisa bacha hai | hinglish | balance | ✅ balance (0.9) | ✅ balance (0.99) | ✅ balance (0.9) |
| Account mein kitne rupaye hain abhi | hinglish | balance | ✅ balance (0.9) | ✅ balance (0.99) | ✅ balance (0.9) |
| Meri FD kab khatam hogi | hinglish | fd | ✅ fd (0.9) | ✅ fd (0.99) | ✅ fd (0.9) |
| Loan ki agli kisht kitni hai | hinglish | loan_emi | ✅ loan_emi (0.9) | ✅ loan_emi (0.98) | ✅ loan_emi (0.9) |
| Card chori ho gaya, turant band karo | hinglish | card_block | ✅ card_block (0.9) | ✅ card_block (0.99) | ✅ card_block (0.9) |
| Online payment wala option band kar do card pe | hinglish | card_controls | ✅ card_controls (0.9) | ✅ card_controls (0.97) | ✅ card_controls (0.9) |
| Kal kya kya kharcha hua mera dikhao | hinglish | txn_history | ✅ txn_history (0.9) | ✅ txn_history (0.97) | ✅ txn_history (0.9) |
| Credit card ka kitna dena baaki hai | hinglish | credit_card | ✅ credit_card (0.85) | ✅ credit_card (0.95) | ✅ credit_card (0.85) |
| Mere account se paise nikal gaye, maine kuch nahi kiya | hinglish | dispute | ✅ dispute (0.9) | ✅ dispute (0.98) | ✅ dispute (0.9) |
| Mujhe kisi banda se baat karwao | hinglish | human_agent | ❌ unknown (0.2) | ✅ human_agent (0.99) | ✅ human_agent (0.99) |
| Senior citizen ko FD pe kitna byaj milta hai | hinglish | kb | ✅ kb (0.8) | ✅ kb (0.97) | ✅ kb (0.8) |
| Naya account kholne ke liye kya kya lagega | hinglish | kb | ✅ kb (0.8) | ✅ kb (0.97) | ✅ kb (0.8) |
| Gold loan kaise milta hai | hinglish | kb | ✅ kb (0.8) | ✅ kb (0.97) | ✅ kb (0.8) |
| Aaj match kaun jeetega | hinglish | unknown | ✅ unknown (0.2) | ✅ unknown (0.99) | ✅ unknown (0.2) |
| Mera saara hisaab kitaab batao | hinglish | summary | ❌ unknown (0.2) | ✅ summary (0.94) | ✅ summary (0.94) |
| मेरे खाते में कितने रुपये बचे हैं | hi | balance | ❌ unknown (0.2) | ✅ balance (0.99) | ✅ balance (0.99) |
| मेरी सावधि जमा कब पूरी होगी | hi | fd | ❌ unknown (0.2) | ✅ fd (0.97) | ✅ fd (0.97) |
| अगली किस्त कितने की है | hi | loan_emi | ✅ loan_emi (0.9) | ✅ loan_emi (0.97) | ✅ loan_emi (0.9) |
| मेरा कार्ड गुम हो गया है उसे बंद कीजिए | hi | card_block | ✅ card_block (0.9) | ✅ card_block (0.97) | ✅ card_block (0.9) |
| एटीएम से पैसे निकालना बंद कर दो | hi | card_controls | ✅ card_controls (0.9) | ❌ card_block (0.97) | ✅ card_controls (0.9) |
| पिछले हफ्ते के लेनदेन दिखाइए | hi | txn_history | ✅ txn_history (0.9) | ✅ txn_history (0.98) | ✅ txn_history (0.9) |
| क्रेडिट कार्ड का कितना भुगतान बाकी है | hi | credit_card | ✅ credit_card (0.85) | ✅ credit_card (0.97) | ✅ credit_card (0.85) |
| मेरे खाते से बिना बताए पैसे कट गए | hi | dispute | ✅ dispute (0.9) | ✅ dispute (0.98) | ✅ dispute (0.9) |
| किसी अधिकारी से बात कराइए | hi | human_agent | ❌ unknown (0.2) | ✅ human_agent (0.97) | ✅ human_agent (0.97) |
| बचत खाता खोलने के लिए कौन से कागज़ चाहिए | hi | kb | ✅ kb (0.8) | ✅ kb (0.98) | ✅ kb (0.8) |
| होम लोन की ब्याज दर क्या है | hi | kb | ✅ kb (0.8) | ✅ kb (0.98) | ✅ kb (0.8) |
| आज मौसम कैसा रहेगा | hi | unknown | ✅ unknown (0.2) | ✅ unknown (0.98) | ✅ unknown (0.2) |
| મારા ખાતામાં કેટલા પૈસા બચ્યા છે | gu | balance | ✅ balance (0.9) | ✅ balance (0.92) | ✅ balance (0.9) |
| ખાતામાં અત્યારે કેટલી રકમ છે | gu | balance | ✅ balance (0.9) | ✅ balance (0.96) | ✅ balance (0.9) |
| મારી ફિક્સ્ડ ડિપોઝિટ ક્યારે પૂરી થાય છે | gu | fd | ✅ fd (0.9) | ✅ fd (0.96) | ✅ fd (0.9) |
| લોનનો આગલો હપ્તો કેટલો છે | gu | loan_emi | ✅ loan_emi (0.9) | ✅ loan_emi (0.98) | ✅ loan_emi (0.9) |
| ક્રેડિટ કાર્ડ પર કેટલું ભરવાનું છે | gu | credit_card | ✅ credit_card (0.85) | ❌ kb (0.93) | ✅ credit_card (0.85) |
| ગઈકાલે ક્યાં ક્યાં ખર્ચ થયો તે બતાવો | gu | txn_history | ✅ txn_history (0.9) | ✅ txn_history (0.7) | ✅ txn_history (0.9) |
| મારું કાર્ડ ચોરાઈ ગયું છે, તરત બંધ કરો | gu | card_block | ✅ card_block (0.9) | ✅ card_block (0.97) | ✅ card_block (0.9) |
| કાર્ડથી ઓનલાઈન ખરીદી બંધ કરી દો | gu | card_controls | ✅ card_controls (0.9) | ❌ unknown (0.78) | ✅ card_controls (0.9) |
| કોઈએ મારી જાણ વગર મારા ખાતામાંથી પૈસા કાઢ્યા છે | gu | dispute | ❌ unknown (0.2) | ❌ unknown (0.9) | ❌ unknown (0.2) |
| મને બેંકના માણસ જોડે વાત કરાવો | gu | human_agent | ✅ human_agent (0.95) | ❌ kb (0.94) | ✅ human_agent (0.95) |
| નવું ખાતું ખોલાવવા શું શું લાવવું પડે | gu | kb | ✅ kb (0.8) | ✅ kb (0.93) | ✅ kb (0.8) |
| હેલ્થ વીમો મળે છે તમારી પાસે | gu | kb | ✅ kb (0.8) | ✅ kb (0.96) | ✅ kb (0.8) |
| એક વર્ષની એફડી પર કેટલું વ્યાજ મળે | gu | kb | ✅ kb (0.8) | ❌ fd (0.92) | ✅ kb (0.8) |
| આજે ક્રિકેટ મેચ કોણ જીત્યું | gu | unknown | ✅ unknown (0.2) | ✅ unknown (0.95) | ✅ unknown (0.2) |
| म्हारै खाता में कित्ता रिपिया बच्या है | raj | balance | ✅ balance (0.9) | – | – |
| म्हनै बतावो खाता में कित्तो पईसो पड़्यो है | raj | balance | ❌ unknown (0.2) | – | – |
| म्हारी एफडी कद पूरी होसी | raj | fd | ✅ fd (0.9) | – | – |
| लोन री अगली किस्त कित्ती है | raj | loan_emi | ✅ loan_emi (0.9) | – | – |
| क्रेडिट कार्ड रो कित्तो भरणो है | raj | credit_card | ✅ credit_card (0.85) | – | – |
| काल कठै कठै खरचो होयो बतावो | raj | txn_history | ✅ txn_history (0.9) | – | – |
| म्हारो कार्ड कोई चोर लेग्यो, फटाफट बंद करो | raj | card_block | ✅ card_block (0.9) | – | – |
| कार्ड सूं ऑनलाइन खरीदारी बंद करद्यो | raj | card_controls | ✅ card_controls (0.9) | – | – |
| म्हारै खाता सूं बिना बताये पईसा काट लिया | raj | dispute | ❌ unknown (0.2) | – | – |
| म्हनै बैंक रै किणी आदमी सूं बात करणी है | raj | human_agent | ✅ human_agent (0.95) | – | – |
| नयो खातो खोलण सारू कांई कांई लागसी | raj | kb | ✅ kb (0.8) | – | – |
| एक साल री एफडी माथै कित्तो ब्याज मिलसी | raj | kb | ✅ kb (0.8) | – | – |
| mharo card gum hogyo, band kar dyo | raj | card_block | ✅ card_block (0.9) | – | – |
| आज जैपर में मौसम कैड़ो रैसी | raj | unknown | ✅ unknown (0.2) | – | – |
