import pytest
from agriyield import speech, voice_input as V


def test_number_words_become_digits():
    f = V.number_words_to_digits
    assert f("three hundred and fifty mm") == "350 mm"
    assert f("about two hundred") == "about 200"
    assert f("one thousand") == "1000"
    assert f("thirty two degrees") == "32 degrees"
    assert f("I have maize and rice") == "I have maize and rice"


def test_full_sentence_with_numbers():
    farm, est, notes = V.parse_farm_text("I have a maize farm. It rained about three hundred millimeters this season. "
                                         "I applied fertilizer but I did not irrigate. It is about 32 degrees.")
    assert farm == {"crop": "Maize", "rainfall_mm": 300.0, "temperature_celsius": 32.0, "fertilizer_used": True, "irrigation_used": False}
    assert est == []


def test_words_instead_of_numbers_are_marked_as_estimates():
    farm, est, _ = V.parse_farm_text("There has been no rain for weeks and it is hot. I did not use fertiliser and I have no irrigation.")
    assert farm["rainfall_mm"] == 200.0 and farm["temperature_celsius"] == 34.0
    assert farm["fertilizer_used"] is False and farm["irrigation_used"] is False
    assert set(est) == {"rainfall_mm", "temperature_celsius"} and "crop" not in farm


def test_positive_mentions_and_other_crop_names():
    farm, _, _ = V.parse_farm_text("Rice farm, it rained heavily, I put fertilizer and I water the farm")
    assert farm == {"crop": "Rice", "rainfall_mm": 850.0, "fertilizer_used": True, "irrigation_used": True}
    assert V.parse_farm_text("my corn is doing well")[0]["crop"] == "Maize"


def test_negation_only_applies_to_its_own_clause():
    farm, _, _ = V.parse_farm_text("I did not apply fertilizer but I used irrigation")
    assert farm["fertilizer_used"] is False and farm["irrigation_used"] is True
    farm, _, _ = V.parse_farm_text("I have no fertilizer and no irrigation")
    assert farm["fertilizer_used"] is False and farm["irrigation_used"] is False


def test_unsupported_crop_is_reported_not_guessed():
    farm, _, notes = V.parse_farm_text("I grow cassava and it rained 400 mm")
    assert "crop" not in farm and notes and farm["rainfall_mm"] == 400.0


def test_nothing_recognised_gives_an_empty_result():
    assert V.parse_farm_text("Good morning, how are you")[0] == {}


def test_values_outside_the_model_range_are_pulled_in_with_a_note():
    farm, notes = V.fit_to_model_range({"rainfall_mm": 2000.0, "temperature_celsius": 10.0, "crop": "Maize"})
    assert farm["rainfall_mm"] == 1000.0 and farm["temperature_celsius"] == 15.0 and len(notes) == 2


# ---------------- the speech services (with a fake Khaya client) ----------------
class FakeKhaya:
    def __init__(self, fail_first=False): self.calls, self.fail_first = [], fail_first
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def transcribe(self, path, code):
        import os
        assert os.path.exists(path) and open(path, "rb").read() == b"RIFFdata"
        self.calls.append(("asr", code))
        if self.fail_first and code == "twi": raise ValueError("bad code")
        return type("R", (), {"text": " Mewɔ aburo afuo "})()
    def translate(self, text, pair):
        self.calls.append(("tr", pair))
        if pair == "tw-en": raise ValueError("unsupported pair")
        return type("R", (), {"text": "I have a maize farm. It rained 300 mm."})()


def test_transcribe_and_translate_with_fallback_codes(monkeypatch):
    monkeypatch.setenv("KHAYA_API_KEY", "x")
    fake = FakeKhaya(fail_first=True)
    monkeypatch.setattr(speech, "_client", lambda: fake)
    assert speech.transcribe_twi(b"RIFFdata") == "Mewɔ aburo afuo"
    assert speech.translate_twi_to_english("Mewɔ aburo afuo").startswith("I have a maize farm")
    assert fake.calls == [("asr", "twi"), ("asr", "tw"), ("tr", "tw-en"), ("tr", "twi-eng")]


def test_whole_chain_from_audio_to_farm_values(monkeypatch):
    monkeypatch.setenv("KHAYA_API_KEY", "x")
    monkeypatch.setattr(speech, "_client", lambda: FakeKhaya())
    r = V.understand_speech(b"RIFFdata")
    assert r["twi"] == "Mewɔ aburo afuo" and r["farm"] == {"crop": "Maize", "rainfall_mm": 300.0}


def test_speech_services_need_a_key_and_report_failures(monkeypatch):
    monkeypatch.delenv("KHAYA_API_KEY", raising=False)
    with pytest.raises(speech.SpeechError): speech.transcribe_twi(b"x")
    with pytest.raises(speech.SpeechError): speech.translate_twi_to_english("x")
    monkeypatch.setenv("KHAYA_API_KEY", "x")
    def boom(): raise RuntimeError("offline")
    monkeypatch.setattr(speech, "_client", boom)
    with pytest.raises(speech.SpeechError): speech.transcribe_twi(b"x")
