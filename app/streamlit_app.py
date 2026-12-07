"""AgriYield Ghana dashboard (Streamlit). It talks to the REST API, so start the API first
(or just run:  python run_demo.py)."""
import os
import matplotlib.pyplot as plt
import pandas as pd
import requests
import streamlit as st

CROPS = ["Maize", "Rice", "Cotton", "Soybean", "Wheat", "Barley"]
st.set_page_config(page_title="AgriYield", layout="centered")

st.title("AgriYield")

# ---------------- sidebar ----------------
api_url = st.sidebar.text_input("API address", os.getenv("API_URL", "http://127.0.0.1:8000")).rstrip("/")
use_llm = st.sidebar.checkbox("Use the AI advisor", value=True, help="Needs ANTHROPIC_API_KEY on the API server; otherwise standard advice is shown.")


def api(path, payload=None, params=None, raw=False):
    try:
        r = requests.post(f"{api_url}{path}", json=payload, params=params, timeout=60) if payload is not None else requests.get(f"{api_url}{path}", timeout=10)
    except requests.exceptions.ConnectionError:
        st.error(f"Cannot reach the API at {api_url}. Start it with:  uvicorn api.main:app   (or run  python run_demo.py).")
        st.stop()
    if r.status_code != 200:
        st.error(f"API error {r.status_code}: {r.text[:300]}")
        st.stop()
    return r.content if raw else r.json()


health = api("/health")
if not health["model_loaded"]:
    st.error("The model file is missing. Run  python scripts/train.py  once, then restart the API.")
    st.stop()
st.sidebar.success("API connected")
st.sidebar.write("AI advisor key found" if health["llm_configured"] else "No AI key set: standard advice will be used")

# ---------------- inputs ----------------
with st.form("farm"):
    crop = st.selectbox("Crop", CROPS)
    rain = st.slider("Seasonal rainfall (mm)", 100, 1000, 550, 10)
    temp = st.slider("Average temperature (C)", 15, 40, 27)
    c1, c2 = st.columns(2)
    fert = c1.checkbox("Fertiliser applied")
    irr = c2.checkbox("Irrigation used")
    go = st.form_submit_button("Predict yield", type="primary", width="stretch")

if go:
    farm = {"crop": crop, "rainfall_mm": rain, "temperature_celsius": temp, "fertilizer_used": fert, "irrigation_used": irr}
    with st.spinner("Working out the prediction and advice..."):
        st.session_state["res"] = {
            "farm": farm, "pred": api("/predict", farm), "whatif": api("/whatif", farm),
            "advise": api("/advise", farm, params={"use_llm": use_llm}),
            "pdf": api("/report", farm, params={"use_llm": use_llm}, raw=True)}

res = st.session_state.get("res")
if not res:
    st.info("Set the farm conditions above and press **Predict yield**.")
    st.stop()

pred, whatif, advice = res["pred"], res["whatif"], res["advise"]["advice"]

# ---------------- prediction ----------------
st.header("Expected yield")
m1, m2, m3 = st.columns(3)
m1.metric("Expected", f"{pred['expected']:.2f} t/ha")
m2.metric(f"{int(pred['interval_level'] * 100)}% range", f"{pred['low']:.1f} to {pred['high']:.1f}")
m3.metric("Chance of low yield", f"{pred['p_low'] * 100:.0f}%", help="Probability that yield is below 3.0 t/ha")
{"High": st.error, "Moderate": st.warning, "Low": st.success}[pred["risk"]](f"Low-yield risk: **{pred['risk']}**")
for w in pred["warnings"]:
    st.warning(w)

fig, ax = plt.subplots(figsize=(7, 1.6))
ax.barh([0], [pred["high"] - pred["low"]], left=pred["low"], color="#A5D6A7", height=0.5)
ax.plot([pred["expected"]], [0], "D", color="#1B5E20", markersize=9)
ax.axvline(3.0, color="red", ls="--", lw=1); ax.text(3.0, 0.42, " low-yield line (3.0)", color="red", fontsize=8, va="bottom")
ax.set_yticks([]); ax.set_xlim(0, 10); ax.set_xlabel("Yield (t/ha)"); ax.set_title("Expected yield and range", fontsize=10)
st.pyplot(fig); plt.close(fig)

# ---------------- explanation ----------------
st.header("Why this prediction")
st.caption(f"Effect of each factor compared with a typical farm ({pred['typical_yield']:.2f} t/ha).")
d = pd.DataFrame(pred["drivers"]).sort_values("shap")
fig, ax = plt.subplots(figsize=(7, 2.4))
ax.barh(d["label"], d["shap"], color=["#C62828" if v < 0 else "#2E7D32" for v in d["shap"]])
ax.axvline(0, color="black", lw=0.8); ax.set_xlabel("Change in yield (t/ha)")
st.pyplot(fig); plt.close(fig)

# ---------------- what-if ----------------
st.header("What if...?")
sc = pd.DataFrame(whatif["scenarios"])[["name", "expected", "delta"]]
sc.columns = ["Scenario", "Expected yield (t/ha)", "Change (t/ha)"]
st.dataframe(sc.style.format({"Expected yield (t/ha)": "{:.2f}", "Change (t/ha)": "{:+.2f}"}), hide_index=True, width="stretch")
curve = pd.DataFrame(whatif["rainfall_curve"]).set_index("rainfall_mm").rename(columns={"expected": "Expected", "low": "Low", "high": "High"})
st.caption("Yield across different rainfall amounts (other conditions unchanged)")
st.line_chart(curve, x_label="Rainfall (mm)", y_label="Yield (t/ha)")

# ---------------- advisor ----------------
st.header("AI Farm Advisor")
st.write(advice["text"])
st.caption("Written by an AI model and checked against the model's facts." if advice["source"] == "llm"
           else "Standard advice built from the model's results (the AI advisor is not connected or failed a safety check).")
with st.expander("Guidance notes used"):
    for s in advice["sources"]:
        st.write("- " + s)
    if advice["guardrail_problems"]:
        st.caption("Advisor notes: " + "; ".join(advice["guardrail_problems"]))

st.download_button("Download advisory (PDF)", res["pdf"], file_name="agriyield_advisory.pdf", mime="application/pdf", width="stretch")
st.caption("Decision support only, not a guarantee. Check with your local agricultural extension officer.")
