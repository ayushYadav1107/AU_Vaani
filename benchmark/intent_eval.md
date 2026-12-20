# Intent understanding: rules vs LLM vs hybrid

Run: 2026-12-20 15:53 · modes: rules · LLM modes not run (needs `--llm` and model access)

*Tuned* = turns the rules were written against. *Held-out* = paraphrases written and labelled before being run, never used to tune the rules. *Abstained* = said "unknown" so Vaani asks again (safe). *Confident & wrong* = confidence ≥ 0.7 on the wrong intent (Vaani proceeds; bank actions still need verification and a yes).

**First held-out run (2026-12-19, before any fix): rules 74% (31/42), 10 abstained, 1 confident & wrong** ("Mere account se paise nikal gaye, maine kuch nahi kiya" → goodbye). That line then drove a fix and a regression call in the benchmark, so later held-out figures are slightly optimistic for it.

| Mode | Set | Accuracy | English | Hindi | Hinglish | Gujarati | Abstained | Confident & wrong | ECE | p50 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| rules | tuned | **100%** (30/30) | 13/13 | 5/5 | 12/12 | – | 0 | 0 | 0.127 | 0.2 |
| rules | held-out | **76%** (32/42) | 10/15 | 9/12 | 13/15 | – | 10 | 0 | 0.099 | 0.2 |
| rules | held-out-gujarati | **86%** (12/14) | – | – | – | 12/14 | 2 | 0 | 0.132 | 0.2 |

## Calibration (tuned + held-out)

Does the stated confidence match how often the intent is right?

| Mode | Confidence bin | Turns | Mean confidence | Actual accuracy |
|---|---|---|---|---|
| rules | 0.00–0.50 | 13 | 0.2 | 0.23 |
| rules | 0.70–0.85 | 14 | 0.8 | 1.0 |
| rules | 0.85–1.00 | 45 | 0.9 | 1.0 |
| rules | **ECE** | 72 | | **0.11** |

## Held-out turns

| Utterance | Lang | Gold | rules |
|---|---|---|---|
| How much money is left in my savings? | en | balance | ✅ balance (0.9) |
| Can you check what I've got in my account right now | en | balance | ❌ unknown (0.2) |
| When is my deposit going to mature | en | fd | ✅ fd (0.9) |
| What's the payout on my fixed deposit at maturity | en | fd | ✅ fd (0.9) |
| How much is my next loan installment | en | loan_emi | ✅ loan_emi (0.9) |
| My card got stolen at the station, please freeze it | en | card_block | ✅ card_block (0.9) |
| Stop my debit card from working at shops | en | card_controls | ✅ card_controls (0.9) |
| Show me where my money went this week | en | txn_history | ❌ unknown (0.2) |
| What do I owe on my credit card | en | credit_card | ✅ credit_card (0.85) |
| Someone took 5000 from my account without asking me | en | dispute | ❌ unknown (0.2) |
| Let me speak to someone from the bank | en | human_agent | ❌ unknown (0.2) |
| What's needed to open a joint account | en | kb | ❌ unknown (0.2) |
| Which savings account doesn't need a minimum balance | en | kb | ✅ kb (0.8) |
| Is there any fee for an extra cheque book | en | kb | ✅ kb (0.8) |
| Will it rain tomorrow in Jaipur | en | unknown | ✅ unknown (0.2) |
| Mere khaate mein kitna paisa bacha hai | hinglish | balance | ✅ balance (0.9) |
| Account mein kitne rupaye hain abhi | hinglish | balance | ✅ balance (0.9) |
| Meri FD kab khatam hogi | hinglish | fd | ✅ fd (0.9) |
| Loan ki agli kisht kitni hai | hinglish | loan_emi | ✅ loan_emi (0.9) |
| Card chori ho gaya, turant band karo | hinglish | card_block | ✅ card_block (0.9) |
| Online payment wala option band kar do card pe | hinglish | card_controls | ✅ card_controls (0.9) |
| Kal kya kya kharcha hua mera dikhao | hinglish | txn_history | ✅ txn_history (0.9) |
| Credit card ka kitna dena baaki hai | hinglish | credit_card | ✅ credit_card (0.85) |
| Mere account se paise nikal gaye, maine kuch nahi kiya | hinglish | dispute | ✅ dispute (0.9) |
| Mujhe kisi banda se baat karwao | hinglish | human_agent | ❌ unknown (0.2) |
| Senior citizen ko FD pe kitna byaj milta hai | hinglish | kb | ✅ kb (0.8) |
| Naya account kholne ke liye kya kya lagega | hinglish | kb | ✅ kb (0.8) |
| Gold loan kaise milta hai | hinglish | kb | ✅ kb (0.8) |
| Aaj match kaun jeetega | hinglish | unknown | ✅ unknown (0.2) |
| Mera saara hisaab kitaab batao | hinglish | summary | ❌ unknown (0.2) |
| मेरे खाते में कितने रुपये बचे हैं | hi | balance | ❌ unknown (0.2) |
| मेरी सावधि जमा कब पूरी होगी | hi | fd | ❌ unknown (0.2) |
| अगली किस्त कितने की है | hi | loan_emi | ✅ loan_emi (0.9) |
| मेरा कार्ड गुम हो गया है उसे बंद कीजिए | hi | card_block | ✅ card_block (0.9) |
| एटीएम से पैसे निकालना बंद कर दो | hi | card_controls | ✅ card_controls (0.9) |
| पिछले हफ्ते के लेनदेन दिखाइए | hi | txn_history | ✅ txn_history (0.9) |
| क्रेडिट कार्ड का कितना भुगतान बाकी है | hi | credit_card | ✅ credit_card (0.85) |
| मेरे खाते से बिना बताए पैसे कट गए | hi | dispute | ✅ dispute (0.9) |
| किसी अधिकारी से बात कराइए | hi | human_agent | ❌ unknown (0.2) |
| बचत खाता खोलने के लिए कौन से कागज़ चाहिए | hi | kb | ✅ kb (0.8) |
| होम लोन की ब्याज दर क्या है | hi | kb | ✅ kb (0.8) |
| आज मौसम कैसा रहेगा | hi | unknown | ✅ unknown (0.2) |
| મારા ખાતામાં કેટલા પૈસા બચ્યા છે | gu | balance | ✅ balance (0.9) |
| ખાતામાં અત્યારે કેટલી રકમ છે | gu | balance | ✅ balance (0.9) |
| મારી ફિક્સ્ડ ડિપોઝિટ ક્યારે પૂરી થાય છે | gu | fd | ✅ fd (0.9) |
| લોનનો આગલો હપ્તો કેટલો છે | gu | loan_emi | ✅ loan_emi (0.9) |
| ક્રેડિટ કાર્ડ પર કેટલું ભરવાનું છે | gu | credit_card | ✅ credit_card (0.85) |
| ગઈકાલે ક્યાં ક્યાં ખર્ચ થયો તે બતાવો | gu | txn_history | ✅ txn_history (0.9) |
| મારું કાર્ડ ચોરાઈ ગયું છે, તરત બંધ કરો | gu | card_block | ✅ card_block (0.9) |
| કાર્ડથી ઓનલાઈન ખરીદી બંધ કરી દો | gu | card_controls | ✅ card_controls (0.9) |
| કોઈએ મારી જાણ વગર મારા ખાતામાંથી પૈસા કાઢ્યા છે | gu | dispute | ❌ unknown (0.2) |
| મને બેંકના માણસ જોડે વાત કરાવો | gu | human_agent | ❌ unknown (0.2) |
| નવું ખાતું ખોલાવવા શું શું લાવવું પડે | gu | kb | ✅ kb (0.8) |
| હેલ્થ વીમો મળે છે તમારી પાસે | gu | kb | ✅ kb (0.8) |
| એક વર્ષની એફડી પર કેટલું વ્યાજ મળે | gu | kb | ✅ kb (0.8) |
| આજે ક્રિકેટ મેચ કોણ જીત્યું | gu | unknown | ✅ unknown (0.2) |
