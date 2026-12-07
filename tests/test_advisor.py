import pytest
from agriyield.advisor import build_payload, check_guardrails, generate_advice, retrieve, template_advice, DISCLAIMER


@pytest.fixture()
def payload(bundle):
    return build_payload(bundle, "Maize", 250, 28, False, False)


def good_text(p):
    return (f"What we expect: about {p['expected']} t/ha, in a range of {p['low']} to {p['high']}.\n"
            f"Why: low rainfall is the main factor.\nWhat you can do: consider irrigation.\n{DISCLAIMER}")


def test_retrieval_returns_matching_crop_and_dry_spell_notes(payload):
    titles = [c["title"] for c in retrieve(payload)]
    assert "Maize" in titles and "Low rainfall and dry spells" in titles


def test_template_advice_passes_its_own_guardrails(payload):
    assert check_guardrails(template_advice(payload), payload, retrieve(payload)) == []


def test_guardrail_rejects_invented_numbers(payload):
    bad = good_text(payload).replace("consider irrigation", "expect 47 t/ha next year")
    assert any("47" in p for p in check_guardrails(bad, payload, retrieve(payload)))


def test_guardrail_requires_main_driver_and_disclaimer(payload):
    assert "main yield driver is not mentioned" in check_guardrails("Plant earlier. " + DISCLAIMER, payload, retrieve(payload))
    assert "disclaimer missing" in check_guardrails("Rainfall is low.", payload, retrieve(payload))


def test_valid_llm_answer_is_used(payload):
    r = generate_advice(payload, llm=lambda s, u: good_text(payload))
    assert r["source"] == "llm" and r["guardrail_problems"] == []


def test_llm_answer_with_invented_number_falls_back_to_template(payload):
    r = generate_advice(payload, llm=lambda s, u: good_text(payload) + " Yield will be 99.5 t/ha.")
    assert r["source"] == "template" and r["guardrail_problems"]


def test_llm_failure_falls_back_to_template(payload):
    def boom(s, u): raise TimeoutError()
    r = generate_advice(payload, llm=boom)
    assert r["source"] == "template" and "TimeoutError" in r["guardrail_problems"][0]


def test_no_api_key_uses_template(payload, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert generate_advice(payload)["source"] == "template"


def test_prompt_only_contains_facts_and_notes(payload):
    seen = {}
    generate_advice(payload, llm=lambda s, u: seen.update(system=s, user=u) or good_text(payload))
    assert "FACTS" in seen["user"] and "NOTES" in seen["user"] and "Do not add other numbers" in seen["system"]


# ---------------- Twi ----------------
def test_twi_template_passes_guardrails_and_has_twi_disclaimer(payload):
    from agriyield import i18n
    r = generate_advice(payload, lang="tw")
    assert r["source"] == "template" and r["lang"] == "tw"
    assert i18n.DISCLAIMER["tw"] in r["text"]
    assert check_guardrails(r["text"], payload, retrieve(payload), "tw") == []


def test_twi_text_keeps_the_numbers_from_the_payload(payload):
    from agriyield import i18n
    text = i18n.twi_template_advice(payload)
    assert str(payload["expected"]) in text and str(payload["low"]) in text and str(payload["high"]) in text


def test_twi_llm_answer_with_invented_number_is_rejected(payload):
    from agriyield import i18n
    bad = f"Osu na ɛka nnɔbae no. Nnɔbae bɛyɛ 88.8 tɔn. {i18n.DISCLAIMER['tw']}"
    r = generate_advice(payload, llm=lambda s, u: bad, lang="tw")
    assert r["source"] == "template" and any("88.8" in p for p in r["guardrail_problems"])


def test_every_english_screen_text_has_a_twi_version():
    from agriyield import i18n
    assert set(i18n.UI["en"]) == set(i18n.UI["tw"])
    assert all(i18n.UI["tw"][k].strip() for k in i18n.UI["tw"])
    assert set(i18n.PDF["en"]) == set(i18n.PDF["tw"])
    assert set(i18n.SCENARIO_TW) >= {"Start irrigation", "Apply fertiliser", "Irrigation and fertiliser", "Rainfall 20% lower", "Rainfall 20% higher"}


# ---------------- speaker ----------------
def test_speech_text_has_no_symbols_that_sound_odd():
    from agriyield import speech
    t = speech.clean_for_speech("Why: **Rainfall** lowers yield (-0.74 t/ha); chance 28%.", "en")
    assert "-" not in t and "*" not in t and "%" not in t and "tonnes per hectare" in t and "28 percent" in t


def test_twi_speech_script_is_short_and_uses_the_models_numbers(payload):
    from agriyield import speech
    adv = generate_advice(payload, lang="tw")
    t = speech.make_speech_text(payload, adv, "tw")
    assert str(payload["expected"]) in t and "pɛsɛnt" in t and len(t) < 500 and "%" not in t


def test_ai_written_twi_is_read_as_written(payload):
    from agriyield import speech
    assert "Osu" in speech.make_speech_text(payload, {"source": "llm", "text": "**Osu** na ɛka nnɔbae no."}, "tw")


def test_browser_speaker_html_cannot_be_broken_by_the_text():
    from agriyield import speech
    html = speech.browser_speaker_html('</script><b>x</b> "quoted"', "Listen", "Stop")
    assert html.count("</script>") == 1 and "SpeechSynthesisUtterance" in html


def test_twi_voice_needs_a_key(monkeypatch):
    from agriyield import speech
    monkeypatch.delenv("KHAYA_API_KEY", raising=False)
    assert not speech.tts_configured()
    with pytest.raises(speech.SpeechError):
        speech.synthesise_twi("Me ho yɛ")


def test_twi_voice_with_a_fake_khaya_client_and_fallback_code(monkeypatch):
    from agriyield import speech
    monkeypatch.setenv("KHAYA_API_KEY", "x")
    calls = []

    class R:  audio = b"RIFFfakewav"
    class Fake:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def synthesize(self, text, code, voice):
            calls.append((code, voice))
            if code == "twi": raise ValueError("unsupported")
            return R()
    monkeypatch.setattr(speech, "_client", lambda: Fake())
    audio = speech.synthesise_twi("Me ho yɛ", "male_low")
    assert audio == b"RIFFfakewav" and calls == [("twi", "male_low"), ("tw", "male_low")]
    assert speech.audio_mime(audio) == "audio/wav" and speech.audio_mime(b"ID3xx") == "audio/mpeg"


def test_twi_voice_errors_become_speech_errors(monkeypatch):
    from agriyield import speech
    monkeypatch.setenv("KHAYA_API_KEY", "x")
    def boom(): raise RuntimeError("no network")
    monkeypatch.setattr(speech, "_client", boom)
    with pytest.raises(speech.SpeechError):
        speech.synthesise_twi("Me ho yɛ")
