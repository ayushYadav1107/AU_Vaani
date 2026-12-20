# Listening and speaking

Click the microphone once and talk as you would on the phone. Vaani works out the language, knows when it is your turn, and stops talking when you start.

```mermaid
stateDiagram-v2
  [*] --> Ringing: Start call
  Ringing --> Speaking: her voice is ready
  Speaking --> Listening: she has finished
  Speaking --> Listening: you talk over her
  Listening --> Thinking: you stop talking
  Thinking --> Speaking: reply
  Listening --> Listening: silence
  Speaking --> [*]: goodbye or transfer
```

## Any language, without choosing

A browser's speech recogniser listens in one language only. Set to Hindi, it writes English down as Hindi letters. So Vaani runs three at once on the same audio and keeps the one that reads like real language.

```mermaid
flowchart LR
  mic([I lost my<br/>debit card]) --> en[English recogniser]
  mic --> hi[Hindi recogniser,<br/>also for Rajasthani]
  mic --> gu[Gujarati recogniser]
  en -->|I lost my debit card| pick{{Which one<br/>makes sense?}}
  hi -->|ई लॉस्ट माय डेबिट कार्ड| pick
  gu -->|આઈ લોસ્ટ માય ડેબિટ કાર્ડ| pick
  pick -->|English| reply[Answer in English]
  classDef gate fill:#5b2a9c,stroke:#5b2a9c,color:#ffffff
  class pick gate
```

The choice is made by [`choose`](../../backend/nlu.py) from three signs:

| Sign | Example |
|---|---|
| Everyday words of that language | "मेरा", "है", "કેટલું", "what is my" |
| English or Hindi words spelled in the wrong script count against it | "व्हाट इज माय" |
| Is the sentence understood, and is it the language used so far? | Breaks ties, mainly for short answers such as "yes" |

The versions that aren't used are thrown away. The audit trail notes only which languages were tried. If a browser allows just one recogniser, Vaani listens in the language of the conversation. You can also fix the language under **Listen for**.

## Talking over her

The microphone stays open during the whole call. While Vaani speaks, its loudness is measured 25 times a second and compared with the room noise and with her own echo. When something clearly louder lasts for 0.2 seconds, she stops.

By then your first word has already been said. So the recogniser is given the audio with half a second of delay, and hears the sentence from its beginning.

> [!TIP]
> Headphones work best. With loud speakers close to the microphone she may need a firmer interruption.

## Why the phone rings

Chrome's Hindi voice comes from the internet, and connecting to it takes time once per visit. Vaani hides that wait in three ways: the greeting starts with your click instead of after the server's answer, the voice is connected as soon as the page opens, or on your first click, and the phone rings until she can really be heard.

| From the click on **Start call** to her voice | Time |
|---|---|
| Before, first use of the voice | 2.7 s |
| Now, coming from the home page | 0.4 s |
| Now, after any earlier click on the page | 0.4 s |
| Now, when it is the very first click | 0.6 to 2.6 s, usually about 1 s |

The first two new figures are the median of five fresh starts each, the last one is the range of six, in Chrome 159 on one laptop and one connection. The "before" figure is a single measurement. Expect other numbers elsewhere.

## Gujarati without a Gujarati voice

Edge has a Gujarati voice, Chrome usually doesn't. Gujarati and Devanagari letters are arranged in the same order in Unicode, so the sentence can be rewritten letter by letter and read aloud by the Hindi voice. It sounds like Gujarati with a Hindi accent. The screen always shows Gujarati script.

## Rajasthani without recognition or a voice

No browser offers Rajasthani. It is written in Devanagari like Hindi, so the Hindi recogniser writes it down and the Hindi voice reads the replies. Two limits follow. The recogniser may turn a Rajasthani word into the nearest Hindi one, which Vaani usually still understands, and the voice has a Hindi accent. Say "speak in Rajasthani" to make sure she answers in it.

## Speaking speed

"Slower, please" lowers the speed to 80%, then 60%. "Faster" raises it by the same step, up to 120%. It lasts for the call.

## What was tested

| Tested in Chrome with computer-generated English speech as the microphone | Result |
|---|---|
| English sentences, three recognisers | English kept, 6 of 6 times |
| Interrupting Vaani while she speaks | She stopped and heard the sentence, 6 of 6 times |
| Several turns after a single click | Worked |

Hindi, Rajasthani and Gujarati speech, accents, noise and echo from loudspeakers haven't been measured. The choice between languages is also covered by 13 written cases in `tests/test_speech.py`.

## Privacy

Recognition and voices belong to the browser, and Chrome and Edge may send audio to their own speech service. Nothing is recorded by Vaani. The microphone closes when the call ends.
