"""Read the advice aloud.

* English: the browser's own voice (Web Speech API). Free, needs no key, works in most browsers.
* Twi: the Khaya text-to-speech service from GhanaNLP (https://translation.ghananlp.org). It needs an API key,
  set as KHAYA_API_KEY (in .env, or in Secrets when hosted). Without a key the Twi speaker button explains this.
"""
import json
import os
import re
import tempfile

from . import i18n


class SpeechError(Exception):
    pass


def tts_configured() -> bool:
    return bool(os.getenv("KHAYA_API_KEY"))


# ------------------------------------------------------------------ text to speak
def clean_for_speech(text: str, lang: str = "en") -> str:
    """Remove markup and symbols that sound odd when read aloud (signs before numbers, %, brackets, t/ha)."""
    t = re.sub(r"[*_#`]", "", text)
    t = re.sub(r"(?<![\w.])[+-](?=\d)", "", t)                       # "-0.74" -> "0.74" (the words already say raises/lowers)
    t = t.replace("%", " pɛsɛnt" if lang == "tw" else " percent")
    if lang == "en":
        t = t.replace("t/ha", "tonnes per hectare")
    t = t.replace("(", ", ").replace(")", ",")
    return re.sub(r"\s+", " ", t).replace(" ,", ",").strip()


def make_speech_text(payload: dict, advice: dict, lang: str) -> str:
    """The text that is spoken. For standard Twi advice a short script is used; AI-written advice is read as written."""
    if lang == "tw" and advice["source"] != "llm":
        return clean_for_speech(i18n.twi_speech_script(payload), "tw")
    return clean_for_speech(advice["text"], lang)


# ------------------------------------------------------------------ English: browser voice
def browser_speaker_html(text: str, listen_label: str, stop_label: str, voice_lang: str = "en-GB") -> str:
    js_text = json.dumps(text).replace("</", "<\\/")                  # never let the text close the script tag
    return f"""
<div style="font-family:sans-serif">
 <button onclick="go()" style="padding:8px 16px;font-size:15px;cursor:pointer;border-radius:6px;border:1px solid #2E7D32;background:#2E7D32;color:white">{listen_label}</button>
 <button onclick="window.speechSynthesis.cancel()" style="padding:8px 16px;font-size:15px;cursor:pointer;border-radius:6px;border:1px solid #888;background:white">{stop_label}</button>
</div>
<script>
function go() {{
  const u = new SpeechSynthesisUtterance({js_text});
  u.lang = "{voice_lang}"; u.rate = 0.95;
  window.speechSynthesis.cancel(); window.speechSynthesis.speak(u);
}}
</script>"""


# ------------------------------------------------------------------ Twi: Khaya text-to-speech
def _client():
    from khaya import KhayaClient
    return KhayaClient(os.environ["KHAYA_API_KEY"])


def synthesise_twi(text: str, voice: str = "female") -> bytes:
    """Return audio bytes for Twi text. voice: 'female', 'male_low' or 'male_high'. Raises SpeechError on any problem."""
    if not tts_configured():
        raise SpeechError("KHAYA_API_KEY is not set")
    last = None
    try:
        with _client() as k:
            for code in (os.getenv("KHAYA_TTS_LANG", "twi"), "tw"):          # "twi" = Asante Twi; some versions use "tw"
                try:
                    r = k.synthesize(text[:1000], code, voice)
                    if r.audio:
                        return bytes(r.audio)
                except Exception as e:
                    last = e
    except Exception as e:
        last = e
    raise SpeechError(f"{type(last).__name__}: {last}" if last else "no audio returned")


def audio_mime(data: bytes) -> str:
    if data[:4] == b"RIFF": return "audio/wav"
    if data[:3] == b"ID3" or data[:2] in (b"\xff\xfb", b"\xff\xf3"): return "audio/mpeg"
    if data[:4] == b"OggS": return "audio/ogg"
    return "audio/wav"


# ------------------------------------------------------------------ Twi: speech to text, and Twi to English
def transcribe_twi(wav_bytes: bytes) -> str:
    """Twi speech (WAV audio) -> Twi text, using Khaya speech recognition."""
    if not tts_configured():
        raise SpeechError("KHAYA_API_KEY is not set")
    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    last = None
    try:
        with open(path, "wb") as f:
            f.write(wav_bytes)
        with _client() as k:
            for code in (os.getenv("KHAYA_ASR_LANG", "twi"), "tw"):
                try:
                    text = (k.transcribe(path, code).text or "").strip()
                    if text:
                        return text
                except Exception as e:
                    last = e
    except Exception as e:
        last = e
    finally:
        try: os.unlink(path)
        except OSError: pass
    raise SpeechError(f"{type(last).__name__}: {last}" if last else "no speech was recognised")


def translate_twi_to_english(text: str) -> str:
    """Twi text -> English text, using Khaya translation."""
    if not tts_configured():
        raise SpeechError("KHAYA_API_KEY is not set")
    last = None
    try:
        with _client() as k:
            for pair in ("tw-en", "twi-eng", "twi-en"):                      # the service accepts several spellings
                try:
                    out = (k.translate(text, pair).text or "").strip()
                    if out:
                        return out
                except Exception as e:
                    last = e
    except Exception as e:
        last = e
    raise SpeechError(f"{type(last).__name__}: {last}" if last else "no translation returned")
