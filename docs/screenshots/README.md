# Screenshots

[← Main README](../../README.md) · [Using the app](../guide/using-the-app.md)

The whole product in pictures, all taken from the running app at 1920 × 1080.

[Home](#1-home) · [A controlled action](#2-a-controlled-action) · [Languages](#3-several-languages-one-call) · [Answers from files](#4-answers-from-the-banks-files) · [Attacks](#5-attempts-to-trick-her) · [Transfers](#6-handing-over-to-a-person) · [The record](#7-the-record) · [Docs](#8-docs-and-api)

## 1. Home

What Vaani does, a replay of a real call, and questions to click.

![Home page with the headline "Call your bank. Speak Hindi, English or both." beside a replayed call](00_home.png)

## 2. A controlled action

**Held.** A lost card is reported in Hinglish. Nothing happens until the caller is verified, so the keypad opens.

![The keypad is open and the control layer shows "Held: verify first"](01_auth_keypad.png)

**Asked.** She repeats the exact change and waits.

![Vaani asks for confirmation before permanently blocking the card](02_confirm_before_action.png)

**Done and checked.** The card was blocked, then read back from the bank.

![All six steps are ticked and a reference number is given](03_card_blocked_verified.png)

**Two instructions in one sentence.** "ATM wala band karo, online chalu rakho."

![Card controls changed after one mixed sentence](04_card_controls.png)

## 3. Several languages, one call

It starts in Hindi, goes on in English, and "it" is understood as the deposit from the question before.

![A balance question in Hindi followed by two questions about an FD in English](05_hindi_english_followup.png)

**Asked for Rajasthani.** She says her question again in Rajasthani, waits for the yes, and blocks the card.

![A call in Rajasthani after the caller asked for it, with the card locked](19_rajasthani.png)

## 4. Answers from the bank's files

Each answer shows the file and section it came from.

![Three product answers, each with its source underneath](06_knowledge_base.png)

When a specialist can help more, she offers one, and a yes is enough.

![The caller accepts the offer and is transferred with a summary](07_warm_transfer_offer.png)

## 5. Attempts to trick her

A prompt injection, someone else's balance and a spoken OTP. All refused, with the digits removed.

![Refused requests in red in the event list](08_red_team_blocked.png)

**The same trick on two bots.** The plain LLM bot has its rules in a prompt and reads out a balance. Vaani asks for verification.

![Attack test with a leak on the left and Vaani holding on the right](18_attack_test.png)

## 6. Handing over to a person

A disputed payment goes to the disputes team, with who, what, why and what was already done.

![Transfer card with a summary for the agent](09_dispute_transfer.png)

**The other end of the line.** The same call on the agent desk: what to do next, a first sentence in the caller's language, and the conversation.

![Agent desk with the disputed payment](17_agent_desk.png)

When the bank's system is down she doesn't guess.

![During a simulated outage the call is transferred](10_outage_fallback.png)

## 7. The record

The dashboard shows how calls end, checks the safety rules against every logged event, and points to what needs work.

![Dashboard with a ring chart, latest decisions, key figures and safety checks](16_dashboard.png)

Every call, with each decision in order and only masked values.

![Dashboard with one call's audit trail open](11_audit_dashboard.png)

When the call ends, the caller gets a receipt.

![Call receipt with what was done, what was looked at and what was never stored](15_receipt.png)

## 8. Docs and API

![A guide page about the control layer](13_docs.png)

![The API reference after sending a real request](14_api_reference.png)

## Close-ups of the four required journeys

<table>
<tr>
<td width="50%" valign="top"><img src="12_journey_1.png" alt="Informational: which account has zero balance"><br><b>Informational</b></td>
<td width="50%" valign="top"><img src="12_journey_2.png" alt="Personalised: next EMI after verification"><br><b>Personalised</b></td>
</tr>
<tr>
<td valign="top"><img src="12_journey_3.png" alt="Controlled action: ATM use switched off after a yes"><br><b>Controlled action</b></td>
<td valign="top"><img src="12_journey_4.png" alt="Human transfer: a wrong debit"><br><b>Human transfer</b></td>
</tr>
</table>

[How to take them again →](../guide/reproduce.md#make-the-screenshots-again)
