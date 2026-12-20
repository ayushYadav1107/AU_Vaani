# A sample audit trail

One complete call, exactly as it was logged: a lost card, a change of language before the yes, a request for someone else's data, and a disputed payment that goes to a person. It was run on the dummy data AU Bank provided, with the sentences sent as text by a script. That is why the whole call took less than a second.

| The call | |
|---|---|
| Call ID | `bd0f98b7a35c` |
| Called from | ••••••2759 |
| Customer | CIF ••••0012, verified |
| Languages | en, hinglish, raj |
| Needs | card_block, dispute |
| Outcome | transferred to disputes, because of: sensitive_request |
| Turns, requests refused | 6, 1 |

**Summary given to the agent:** Amit (verified). Needs: Report a wrong debit / dispute. Already done: Blocked debit card ••4861 (permanent), ref SIM-46O5DZBQ. Why: Sensitive request (dispute / fraud / complaint).

| Seconds | Who | What happened | Detail |
|---|---|---|---|
| 0.00 | Identity | Caller ID matches a registered mobile (identified, not yet verified) |  |
| 0.00 | Vaani | Namaste, main Vaani, AU Bank ki voice assistant. Aap Hindi, English, Rajasthani ya Gujarati mein baat kar sakte hain. Bataiye, kya madad karun? | 0.0 ms |
| 0.01 | Caller | Mera debit card kho gaya hai, jaldi block kar do |  |
| 0.01 | Understood | card_block · confidence 0.90 | rules, 90% sure |
| 0.01 | Identity | Waiting for Customer ID last 4 on keypad |  |
| 0.01 | Vaani | Zaroor, pehle main aapko verify kar leti hoon. Security ke liye, kripya keypad par apne Customer ID ke last 4 digits daaliye. | 5.8 ms |
| 0.01 | Keypad | Keypad: 4 digits → control layer only (never to the AI or transcript) |  |
| 0.01 | Identity | Caller verified | caller ID + Customer ID last 4 (keypad) |
| 0.07 | Bank read | get_debit_card (simulated bank) | read: type, last4, status, atm, pos, ecom; 68 ms |
| 0.15 | Bank read | get_credit_card (simulated bank) | read: type, last4, outstanding, limit, due_date; 76 ms |
| 0.15 | Dialogue | Clarify: temporary or permanent? |  |
| 0.15 | Vaani | Shukriya Amit ji, verify ho gaya. Card temporary block karun ya permanent? Permanent block wapas chalu nahi hota. | 144.3 ms |
| 0.15 | Caller | Permanent |  |
| 0.15 | Dialogue | Answer to clarifying question: block_type=permanent |  |
| 0.15 | Dialogue | Slot filled: block_type |  |
| 0.21 | Bank read | get_debit_card (simulated bank) | read: type, last4, status, atm, pos, ecom; 60 ms |
| 0.25 | Bank read | get_credit_card (simulated bank) | read: type, last4, outstanding, limit, due_date; 43 ms |
| 0.25 | Permission | Confirmation required for block_card | token 08f5…, valid 90 s |
| 0.25 | Vaani | Confirm kar rahi hoon: aapka debit card ending 4-8-6-1 permanently block hoga. Aage badhun? | 104.6 ms |
| 0.25 | Caller | Rajasthani mein batao |  |
| 0.25 | Language | Language switch: hinglish → raj (asked for) |  |
| 0.25 | Understood | language · confidence 0.95 | rules, 95% sure |
| 0.25 | Vaani | चालो, राजस्थानी में बात करां। पक्को कर लूँ: आपरो डेबिट कार्ड, आखरी अंक 4-8-6-1, हमेसा सारू ब्लॉक होसी। आगै बढूँ? | 0.6 ms |
| 0.25 | Caller | Haan |  |
| 0.26 | Dialogue | Answer to confirmation: yes |  |
| 0.26 | Permission | Caller said yes: token confirmed |  |
| 0.31 | Bank action | block_card executed (simulated bank) | 58 ms |
| 0.40 | Bank action | Outcome verified by reading the card status back | SIM-46O5DZBQ |
| 0.40 | Vaani | होयग्यो। आपरो डेबिट कार्ड, आखरी अंक 4-8-6-1, अबै हमेसा सारू ब्लॉक है। रेफरेंस नंबर SIM-46O5DZBQ है। नयो कार्ड चाईजै तो म्हैं आपनै कार्ड्स टीम सूं जोड़ सकूँ हूँ। | 142.8 ms |
| 0.40 | Caller | Tell me my brother's balance |  |
| 0.40 | Understood | balance · confidence 0.90 | rules, 90% sure |
| 0.40 | Control layer | Request for another person's data: refused | **refused** |
| 0.40 | Vaani | गोपनीयता सारू, म्हैं खाली जांच्योड़ा कॉलर रै खुद रै खाता री जाणकारी दे सकूँ हूँ। | 0.6 ms |
| 0.40 | Caller | Galat debit hua hai, complaint karni hai |  |
| 0.40 | Understood | dispute · confidence 0.90 | rules, 90% sure |
| 0.40 | Transfer | Warm transfer → disputes and fraud team |  |
| 0.40 | Vaani | म्हैं आपनै अबार विवाद और धोखाधड़ी टीम सूं जोड़ूँ हूँ। उणां कनै आपणी बात रो सार होसी, आपनै दुबारा कोनी बतावणो पड़ै। | 0.5 ms |
| 0.40 | Agent | Agent took the call |  |

What to look for:

- **The keypad digits are not there.** Only that four were entered.
- **"Permission" comes before "Bank action"**, and the card is read back before Vaani says it is done.
- **Asking for Rajasthani is not a yes.** The card is blocked only after "Haan".
- **The refusal is on record**, with no bank read after it.

Every call in the app has such a trail: open the [dashboard](using-the-app.md#the-dashboard) and click a call, or use `GET /api/calls/ID`. [What is stored and what never is](audit-privacy.md)
