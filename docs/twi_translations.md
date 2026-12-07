# Twi (Akan) version

The app has a **Language** switch at the top: **English** or **Twi**. In Twi mode these parts change:
the form labels, the headings and chart labels, the prediction and risk text, the what-if scenario names, the **AI Farm Advisor** advice, the
disclaimer, and the downloadable **PDF**. The technical "Model performance" and "About this model" boxes stay in English.

## How the Twi advice is made
- **Standard Twi advice** is built from the model's results with fixed Twi sentences (`twi_template_advice` in `src/agriyield/i18n.py`). The numbers come straight from the model, so they are never invented.
- **AI-written Twi** (only when an API key is set) asks the language model to write in Twi, using the same safety checks as English: every number must come from the model's facts, the main factor must be named, and the Twi disclaimer must be present. Otherwise the standard Twi advice is used. AI-written Twi can contain mistakes, so check it before relying on it.

## Important: the Twi text needs checking
The Twi wording is a **first draft**. Have a fluent Twi speaker (a lecturer, classmate or extension officer) read it. Words most worth checking:

| Meaning | Current Twi | Where |
|---|---|---|
| rainfall | osu a ɛtɔ | `i18n.py` (`driver_label`, `UI`) |
| fertiliser | fɛtɛlaeza | same |
| irrigation / water | nsuo | same |
| temperature / heat | ɔhyew | same |
| yield / harvest | nnɔbae | `UI` |
| tonne per hectare | tɔn/hɛkta | `UI`, `PDF` |
| risk (kɛse = high, ntam = medium, ketewa = low) | asiane | `RISK`, `UI` |
| dry spell | osu ntɔ bere tenten | `SCENARIO_TW` |
| maize / rice | aburo / ɛmo | `CROP_TW` |
| disclaimer | Eyi yɛ nsɛm a ɛboa wɔ gyinae mu... | `DISCLAIMER` |

## How to correct a word
1. Open `src/agriyield/i18n.py` in VS Code.
2. Find the Twi text with **Ctrl+F** and change the words inside the quotation marks. Do not change the names on the left of the colon, and keep any `{...}` placeholders exactly as they are (for example `{p}` or `{x:.2f}`).
3. Save, then restart the app. Run `python -m pytest -q` to check that nothing broke.

The sentence that the advice builds is in `twi_template_advice` at the bottom of the same file.

## The speaker (read the advice aloud)
Under the advice there is a **speaker button**.

- **English:** uses your browser's own voice. No key, no cost. If you hear nothing, check the device volume and try Chrome or Edge.
- **Twi:** uses the Khaya text-to-speech service from GhanaNLP, which has Asante Twi voices (female, deep male and high male).
  1. Sign up at https://translation.ghananlp.org and subscribe to the text-to-speech API to get a key. Check their plans and credit limits on that site.
  2. Copy `.env.example` to `.env` and paste the key after `KHAYA_API_KEY=`. When hosted online, put `KHAYA_API_KEY = "your-key"` in the app's **Secrets** instead.
  3. Restart the app, switch to **Twi**, press **Predict yield**, then **Tie afotuo no** (Listen).
- Without a key, the Twi button is replaced by a short message explaining how to get one. Everything else still works.
- To protect your credits, each visitor can play 5 Twi voice clips per session (`MAX_TTS_CALLS_PER_SESSION` changes this), and repeated clips are cached.
- The voice reads a short script (the expected yield, the risk, the main factor and one action), not the whole written advice. Percent signs and plus/minus signs are removed so it sounds natural.
- I could not test the Twi voice with a real key, so listen to it once yourself. It may read decimal numbers (such as 1.77) in an unexpected way. If it does, tell me what you hear and I can change how numbers are written for the voice.

## Speaking to the app in Twi (voice input)
A farmer can describe the farm by voice instead of typing. The chain is:

1. **Record:** open **Ka wo afuo no tebea (Twi)** ("Speak your farm conditions"), press the microphone, speak in Twi, press stop.
2. **Understand my voice:** the recording is sent to the Khaya service, which writes it as Twi text and then translates it into English.
3. **Read the farm values:** the app looks for the crop, rainfall, temperature, fertiliser and irrigation in the English text and fills them into the form.
4. **Check and predict:** the app shows what it heard in Twi and in English, says which values it did not hear or only estimated, and asks the farmer (or an officer) to correct anything wrong. Then press **Predict yield**.
5. **Answer in Twi:** the prediction, the advice and the PDF appear in Twi, and the speaker button reads the answer aloud in Twi.

It uses the same `KHAYA_API_KEY` as the Twi voice (speech recognition, translation and text-to-speech are all Khaya services). Each visitor gets 5 voice recordings per session (`MAX_ASR_CALLS_PER_SESSION` changes this).

**What a farmer can say (examples of what the English translation should contain):**
"I have a maize farm. It rained about 300 mm. I applied fertiliser but I did not irrigate. It is about 32 degrees."
The app also understands rough words and marks them as estimates: *no rain* or *drought* (about 200 mm), *heavy rain* (about 850 mm), *hot* (about 34 C), *warm* (about 28 C), *cool* (about 20 C).

**Limits you should know**
- Twi speech recognition and translation can make mistakes. That is why the values are shown for checking before the prediction runs; the app never predicts from a recording without that step.
- The crops the model knows are Maize, Rice, Cotton, Soybean, Wheat and Barley. If the farmer names another crop (for example cassava), the app says so and asks them to choose a crop.
- Values outside the range the model was trained on (rainfall 100 to 1000 mm, temperature 15 to 40 C) are moved to the nearest allowed value, with a note.
- I could not test this with a real microphone or a real key. The parsing rules and the chain are tested with a stand-in service. Please try it once with real Twi speech and tell me what it hears, so the rules can be tuned.
