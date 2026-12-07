"""AgriYield: single-file web app (no separate API needed). It loads the trained model directly.
English and Twi. Run locally:   streamlit run hosted/streamlit_app.py     (hosting: see docs/deployment.md)
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from agriyield import config as C
from agriyield import i18n, speech, voice_input
from agriyield.advisor import build_payload, generate_advice, llm_configured
from agriyield.modeling import load_bundle
from agriyield.pdf_report import build_pdf
from agriyield.scenarios import rainfall_curve

st.set_page_config(page_title="AgriYield", layout="centered")

# On Streamlit Cloud the API key is stored in "Secrets"; copy it to the environment so the advisor can find it
try:
    for k in ("ANTHROPIC_API_KEY", "ADVISOR_MODEL", "ADVISOR_ENABLED", "KHAYA_API_KEY", "KHAYA_TTS_LANG", "KHAYA_ASR_LANG"):
        if k in st.secrets:
            os.environ.setdefault(k, str(st.secrets[k]))
except Exception:
    pass

MAX_AI_CALLS = int(os.getenv("MAX_AI_CALLS_PER_SESSION", "5"))      # protects your API credit on a public link
MAX_TTS_CALLS = int(os.getenv("MAX_TTS_CALLS_PER_SESSION", "5"))
MAX_ASR_CALLS = int(os.getenv("MAX_ASR_CALLS_PER_SESSION", "5"))


def show_html(html: str, height: int):
    """Show the speaker buttons. The HTML is our own fixed page; the advice text inside it is passed as an escaped JSON string."""
    if hasattr(st, "iframe"):
        st.iframe(html, height=height)
    else:
        components.html(html, height=height)


@st.cache_data(show_spinner=False, max_entries=200)
def twi_audio(text: str, voice: str) -> bytes:
    return speech.synthesise_twi(text, voice)


@st.cache_resource
def get_bundle():
    return load_bundle()


try:
    bundle = get_bundle()
except FileNotFoundError:
    st.error("The model file is missing. Run  python scripts/train.py  once, or commit models/model_bundle.json to the repository.")
    st.stop()

st.title("AgriYield")
lang = "tw" if st.radio("Language / Kasa", ["English", "Twi"], horizontal=True, key="lang_choice") == "Twi" else "en"


def T(key, **kw):
    return i18n.t(lang, key, **kw)


# ---------------- model performance (technical, shown in English) ----------------
with st.expander("Model performance (held-out test data)"):
    m = bundle["metrics"]
    if "clf_accuracy" not in m:
        st.info("This model file was made by an older version. Run  python scripts/train.py  again to record accuracy and the confusion matrix.")
    else:
        c = m["confusion"]
        st.write(f"Measured on {m['n_test']:,} farms the models never saw during training.")
        left, right = st.columns(2)
        left.markdown("**Yield prediction (regression)**")
        left.table(pd.DataFrame({"Metric": ["MAE (t/ha)", "MSE", "RMSE (t/ha)", "R-squared", f"{int(m['interval_level'] * 100)}% range coverage"],
                                 "Value": [f"{m['MAE']:.3f}", f"{m['MSE']:.3f}", f"{m['RMSE']:.3f}", f"{m['R2']:.3f}", f"{m['interval_coverage'] * 100:.1f}%"]}).set_index("Metric"))
        right.markdown(f"**Low-yield risk (yield below {C.LOW_YIELD_THRESHOLD:g} t/ha)**")
        right.table(pd.DataFrame({"Metric": ["Accuracy", "Precision", "Recall", "F1-score", "F2-score", "ROC-AUC"],
                                  "Value": [f"{m['clf_accuracy']:.3f}", f"{m['clf_precision']:.3f}", f"{m['clf_recall']:.3f}", f"{m['clf_f1']:.3f}",
                                            f"{m['clf_f2']:.3f}", f"{m['clf_roc_auc']:.3f}"]}).set_index("Metric"))
        st.markdown("**Confusion matrix (number of farms)**")
        st.table(pd.DataFrame([[f"{c['tn']:,}", f"{c['fp']:,}"], [f"{c['fn']:,}", f"{c['tp']:,}"]], index=["Actually not low", "Actually low"],
                              columns=["Predicted not low", "Predicted low"]))
        naive = (c["tn"] + c["fp"]) / m["n_test"]
        st.caption(f"Always guessing 'not low' would give {naive:.1%} accuracy but find no low-yield farms, so recall and F2 matter more than accuracy here. "
                   "The risk threshold is chosen to favour finding low-yield farms (high recall).")

# ---------------- inputs ----------------
for _k, _v in {"f_crop": C.CROPS[0], "f_rain": 550, "f_temp": 27, "f_fert": False, "f_irr": False}.items():
    st.session_state.setdefault(_k, _v)

# ---- speak in Twi: speech -> Twi text -> English -> farm values (filled into the form for the farmer to check)
with st.expander(T("voice_title"), expanded=(lang == "tw")):
    if not speech.tts_configured():
        st.info("Speaking in Twi needs a Khaya API key (free sign-up at translation.ghananlp.org). Add it as KHAYA_API_KEY in the .env file "
                "(or in Secrets when hosted), then restart. See docs/twi_translations.md.")
    else:
        wav = st.audio_input(T("voice_record"), sample_rate=16000, key="mic")
        if wav is not None and st.button(T("voice_understand"), key="understand", width="stretch"):
            if st.session_state.get("asr_calls", 0) >= MAX_ASR_CALLS:
                st.warning("Voice limit for this session reached.")
            else:
                try:
                    with st.spinner("..."):
                        heard = voice_input.understand_speech(wav.getvalue())
                    st.session_state["asr_calls"] = st.session_state.get("asr_calls", 0) + 1
                    farm, range_notes = voice_input.fit_to_model_range(heard["farm"])
                    heard["notes"] += range_notes
                    heard["farm"] = farm
                    if "crop" in farm: st.session_state["f_crop"] = farm["crop"]
                    if "rainfall_mm" in farm: st.session_state["f_rain"] = int(round(farm["rainfall_mm"] / 10) * 10)
                    if "temperature_celsius" in farm: st.session_state["f_temp"] = int(round(farm["temperature_celsius"]))
                    if "fertilizer_used" in farm: st.session_state["f_fert"] = bool(farm["fertilizer_used"])
                    if "irrigation_used" in farm: st.session_state["f_irr"] = bool(farm["irrigation_used"])
                    st.session_state["heard"] = heard
                except speech.SpeechError as e:
                    st.error(f"Could not understand the recording ({e}). Please try again, speaking clearly and close to the microphone.")
        heard = st.session_state.get("heard")
        if heard:
            st.markdown(f"**{T('voice_heard')}:** {heard['twi']}")
            st.markdown(f"**{T('voice_english')}:** {heard['english']}")
            names = {"crop": T("crop"), "rainfall_mm": T("rainfall"), "temperature_celsius": T("temperature"),
                     "fertilizer_used": T("fertiliser"), "irrigation_used": T("irrigation")}
            missing = [n for k, n in names.items() if k not in heard["farm"]]
            if heard["estimated"]:
                st.caption(T("voice_estimated", items=", ".join(names[k] for k in heard["estimated"])))
            if missing:
                st.caption(T("voice_missing", items=", ".join(missing)))
            for note in heard["notes"]:
                st.warning(note)
            st.info(T("voice_check"))

with st.form("farm"):
    crop = st.selectbox(T("crop"), C.CROPS, key="f_crop")
    rain = st.slider(T("rainfall"), 100, 1000, step=10, key="f_rain")
    temp = st.slider(T("temperature"), 15, 40, key="f_temp")
    c1, c2 = st.columns(2)
    fert = c1.checkbox(T("fertiliser"), key="f_fert")
    irr = c2.checkbox(T("irrigation"), key="f_irr")
    go = st.form_submit_button(T("predict"), type="primary", width="stretch")

if go:
    payload = build_payload(bundle, crop, rain, temp, fert, irr)
    st.session_state["res"] = {"payload": payload, "advice": {}, "pdf": {}, "limit": {},
                               "curve": rainfall_curve(bundle, {"rainfall_mm": rain, "temperature_celsius": temp,
                                                                "fertilizer_used": fert, "irrigation_used": irr})}

res = st.session_state.get("res")
if not res:
    st.info(T("start"))
    st.stop()
pred = res["payload"]

# advice and PDF are made once per language (so switching language never wastes AI calls)
if lang not in res["advice"]:
    use_llm = llm_configured() and st.session_state.get("ai_calls", 0) < MAX_AI_CALLS
    with st.spinner("..."):
        adv = generate_advice(pred, use_llm=use_llm, lang=lang)
        if adv["source"] == "llm":
            st.session_state["ai_calls"] = st.session_state.get("ai_calls", 0) + 1
        res["advice"][lang], res["limit"][lang] = adv, llm_configured() and not use_llm
        res["pdf"][lang] = build_pdf(pred, adv, lang)
advice = res["advice"][lang]

# ---------------- prediction ----------------
st.header(T("h_expected"))
m1, m2, m3 = st.columns(3)
m1.metric(T("m_expected"), f"{pred['expected']:.2f} t/ha" if lang == "en" else f"{pred['expected']:.2f} tɔn")
m2.metric(T("m_range", p=pred["interval_level"]), f"{pred['low']:.1f} - {pred['high']:.1f}")
m3.metric(T("m_low"), f"{pred['p_low_pct']}%", help=T("m_low_help", t=f"{C.LOW_YIELD_THRESHOLD:g}"))
{"High": st.error, "Moderate": st.warning, "Low": st.success}[pred["risk"]](f"{T('risk')}: **{i18n.risk_text(lang, pred['risk'])}**")
for w in pred["warnings"]:
    st.warning(w if lang == "en" else "Nsɛm a woato hɔ no bi ka ho a model no ansua; nea yɛkyerɛ no yɛ akwansrɛ.")

fig, ax = plt.subplots(figsize=(7, 1.6))
ax.barh([0], [pred["high"] - pred["low"]], left=pred["low"], color="#A5D6A7", height=0.5)
ax.plot([pred["expected"]], [0], "D", color="#1B5E20", markersize=9)
ax.axvline(C.LOW_YIELD_THRESHOLD, color="red", ls="--", lw=1)
ax.text(C.LOW_YIELD_THRESHOLD, 0.42, T("low_line", t=f"{C.LOW_YIELD_THRESHOLD:g}"), color="red", fontsize=8, va="bottom")
ax.set_yticks([]); ax.set_xlim(0, 10); ax.set_xlabel(T("x_yield")); ax.set_title(T("chart_title"), fontsize=10)
st.pyplot(fig); plt.close(fig)

# ---------------- explanation ----------------
st.header(T("h_why"))
st.caption(T("cap_why", x=pred["typical_yield"]))
d = pd.DataFrame(pred["drivers"])
d["name"] = [i18n.driver_label(lang, r) for r in pred["drivers"]]
d = d.sort_values("shap")
fig, ax = plt.subplots(figsize=(7, 2.6))
ax.barh(d["name"], d["shap"], color=["#C62828" if v < 0 else "#2E7D32" for v in d["shap"]])
ax.axvline(0, color="black", lw=0.8); ax.set_xlabel(T("x_change"))
st.pyplot(fig); plt.close(fig)

# ---------------- what-if ----------------
st.header(T("h_whatif"))
sc = pd.DataFrame(pred["scenarios"])
sc["name"] = [i18n.scenario_name(lang, n) for n in sc["name"]]
sc = sc[["name", "expected", "delta"]]
sc.columns = [T("col_scenario"), T("col_expected"), T("col_change")]
st.dataframe(sc.style.format({T("col_expected"): "{:.2f}", T("col_change"): "{:+.2f}"}), hide_index=True, width="stretch")
curve = pd.DataFrame(res["curve"]).set_index("rainfall_mm").rename(columns={"expected": T("leg_expected"), "low": T("leg_low"), "high": T("leg_high")})
st.caption(T("cap_curve"))
st.line_chart(curve, x_label=T("x_rain"), y_label=T("x_yield"))

# ---------------- advisor ----------------
st.header(T("h_advisor"))
st.write(advice["text"])
st.caption(T("cap_ai") if advice["source"] == "llm" else T("cap_limit") if res["limit"][lang] else T("cap_std"))
with st.expander(T("notes")):
    for s in advice["sources"]:
        st.write("- " + s)
    if advice["guardrail_problems"]:
        st.caption("Advisor notes: " + "; ".join(advice["guardrail_problems"]))

# ---- speaker: read the advice aloud
speak_text = speech.make_speech_text(pred, advice, lang)
if lang == "en":
    show_html(speech.browser_speaker_html(speak_text, T("listen"), T("stop")), 55)
elif not speech.tts_configured():
    st.info("The Twi voice needs a Khaya API key (free sign-up at translation.ghananlp.org). Add it as KHAYA_API_KEY in the .env file "
            "(or in Secrets when hosted), then restart. See docs/twi_translations.md.")
else:
    voice = st.radio(T("voice"), ["female", "male_low", "male_high"], horizontal=True, key="tw_voice",
                     format_func=lambda v: {"female": "Female", "male_low": "Male (deep)", "male_high": "Male (high)"}[v])
    if st.button(T("listen"), key="listen_tw", width="stretch"):
        if st.session_state.get("tts_calls", 0) >= MAX_TTS_CALLS:
            st.warning("Voice limit for this session reached.")
        else:
            try:
                with st.spinner("..."):
                    audio = twi_audio(speak_text, voice)
                st.session_state["tts_calls"] = st.session_state.get("tts_calls", 0) + 1
                st.audio(audio, format=speech.audio_mime(audio), autoplay=True)
            except speech.SpeechError as e:
                st.error(f"Could not make the Twi voice ({e}).")

st.download_button(T("download"), res["pdf"][lang], file_name="agriyield_advisory.pdf", mime="application/pdf", width="stretch")
st.caption(T("disclaimer"))
if lang == "tw":
    st.caption("Twi no yɛ nkyerɛase a ɛtɔ so mmere a ɛho hia sɛ Twi kasafo hwɛ mu. (Twi text is a draft: please have a Twi speaker check it.)")
with st.expander("About this model"):
    st.write(f"Trained on a synthetic crop yield dataset that is not specific to Ghana, so treat results as a demonstration, "
             f"not as advice for real farms. On held-out data it reaches R² {bundle['metrics']['R2']:.2f}, and its "
             f"{int(bundle['metrics']['interval_level'] * 100)}% range contains the true yield {bundle['metrics']['interval_coverage'] * 100:.0f}% of the time.")
