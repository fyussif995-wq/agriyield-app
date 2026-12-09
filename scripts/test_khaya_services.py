"""Check that your Khaya key works for all three services the app uses."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except Exception:
    pass

from agriyield import speech

SAMPLE = "Nea yɛhwɛ kwan ma aburo: ɛbɛyɛ 3.5 tɔn wɔ hɛkta biara so."

if not speech.tts_configured() or "your-" in os.getenv("KHAYA_API_KEY", ""):
    sys.exit("No real Khaya key found in .env (the KHAYA_API_KEY line still has the placeholder text, or is missing).")

results = {}
wav = None
try:
    audio = speech.synthesise_twi(SAMPLE, "female")
    wav = ROOT / "twi_voice_test.wav"
    wav.write_bytes(audio)
    results["1. Text to speech (the app speaks)"] = f"OK ({len(audio):,} bytes saved to {wav.name})"
except speech.SpeechError as e:
    results["1. Text to speech (the app speaks)"] = f"FAILED: {e}"

heard = None
if wav is not None:
    try:
        heard = speech.transcribe_twi(wav.read_bytes())
        results["2. Speech to text (the farmer speaks)"] = f"OK, it heard: {heard}"
    except speech.SpeechError as e:
        results["2. Speech to text (the farmer speaks)"] = f"FAILED: {e}"
else:
    results["2. Speech to text (the farmer speaks)"] = "skipped (needs step 1 first)"

try:
    english = speech.translate_twi_to_english(heard or SAMPLE)
    results["3. Translation Twi -> English"] = f"OK: {english}"
except speech.SpeechError as e:
    results["3. Translation Twi -> English"] = f"FAILED: {e}"

print()
for name, res in results.items():
    print(f"{name}\n   {res}\n")
if all(r.startswith("OK") for r in results.values()):
    print("All three services work with this key.")
else:
    print("At least one service failed. Check the key, that it covers that service, and that you have credit.")
