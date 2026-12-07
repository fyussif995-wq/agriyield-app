"""Languages: English ("en") and Twi / Akan ("tw").

ALL Twi wording lives in this file, so it is easy to correct. The Twi text was written as a first draft and should be
reviewed by a fluent Twi speaker (see docs/twi_translations.md). To change a word, edit the text inside the quotes.
"""

# ------------------------------------------------------------------ screen text
UI = {
    "en": {
        "language": "Language",
        "crop": "Crop", "rainfall": "Seasonal rainfall (mm)", "temperature": "Average temperature (C)",
        "fertiliser": "Fertiliser applied", "irrigation": "Irrigation used",
        "predict": "Predict yield",
        "start": "Set the farm conditions above and press **Predict yield**.",
        "h_expected": "Expected yield", "m_expected": "Expected", "m_range": "{p}% range", "m_low": "Chance of low yield",
        "m_low_help": "Probability that yield is below {t} t/ha", "risk": "Low-yield risk",
        "chart_title": "Expected yield and range", "x_yield": "Yield (t/ha)", "low_line": " low-yield line ({t})",
        "h_why": "Why this prediction", "cap_why": "Effect of each factor compared with a typical farm ({x:.2f} t/ha).",
        "x_change": "Change in yield (t/ha)",
        "h_whatif": "What if...?", "col_scenario": "Scenario", "col_expected": "Expected yield (t/ha)", "col_change": "Change (t/ha)",
        "cap_curve": "Yield across different rainfall amounts (other conditions unchanged)", "x_rain": "Rainfall (mm)",
        "leg_expected": "Expected", "leg_low": "Low", "leg_high": "High",
        "h_advisor": "AI Farm Advisor",
        "cap_ai": "Written by an AI model and checked against the model's facts.",
        "cap_std": "Standard advice built from the model's results (the AI advisor is not connected or failed a safety check).",
        "cap_limit": "AI advice limit for this session reached; standard advice is shown.",
        "notes": "Guidance notes used", "download": "Download advisory (PDF)",
        "disclaimer": "Decision support only, not a guarantee. Check with your local agricultural extension officer.",
        "listen": "Listen to the advice", "stop": "Stop", "voice": "Voice",
        "voice_title": "Speak your farm conditions (Twi)",
        "voice_record": "Press the microphone, speak in Twi, then press stop",
        "voice_understand": "Understand my voice", "voice_heard": "What we heard (Twi)", "voice_english": "In English",
        "voice_check": "Check the values below, correct anything that is wrong, then press **Predict yield**.",
        "voice_missing": "We did not hear: {items}", "voice_estimated": "Estimated from your words: {items}",
    },
    "tw": {
        "language": "Kasa",
        "crop": "Nnɔbae", "rainfall": "Osu a ɛtɔ wɔ bere no mu (mm)", "temperature": "Ɔhyew a ɛwɔ hɔ (C)",
        "fertiliser": "Wɔde fɛtɛlaeza too so", "irrigation": "Wɔde nsuo guu so",
        "predict": "Hwɛ nnɔbae a ɛbɛba",
        "start": "Fa afuo no tebea to hɔ wɔ atifi, na pia **Hwɛ nnɔbae a ɛbɛba**.",
        "h_expected": "Nnɔbae a yɛhwɛ kwan sɛ ɛbɛba", "m_expected": "Nea yɛhwɛ kwan", "m_range": "Ntam ({p}%)",
        "m_low": "Sɛ nnɔbae bɛba fam", "m_low_help": "Nea ɛbɛyɛ a nnɔbae no bɛba fam sen {t} tɔn wɔ hɛkta biara so",
        "risk": "Asiane sɛ nnɔbae bɛba fam",
        "chart_title": "Nnɔbae a yɛhwɛ kwan ne ne ntam", "x_yield": "Nnɔbae (tɔn/hɛkta)", "low_line": " fam hye ({t})",
        "h_why": "Nea enti a yɛkyerɛ saa", "cap_why": "Nea ade biara ka wɔ nnɔbae no so, sɛ yɛde toto afuo a ɛtaa yɛ ho ({x:.2f} tɔn/hɛkta).",
        "x_change": "Nsakrae wɔ nnɔbae no mu (tɔn/hɛkta)",
        "h_whatif": "Sɛ yɛsesa biribi a, ɛbɛyɛ dɛn?", "col_scenario": "Sɛ wɔyɛ", "col_expected": "Nnɔbae a yɛhwɛ kwan (tɔn/hɛkta)",
        "col_change": "Nsakrae (tɔn/hɛkta)",
        "cap_curve": "Nnɔbae no sɛ osu a ɛtɔ no sesa (nea aka no gyina hɔ)", "x_rain": "Osu a ɛtɔ (mm)",
        "leg_expected": "Nea yɛhwɛ kwan", "leg_low": "Ase", "leg_high": "Soro",
        "h_advisor": "AI Kuayɛfo Ɔboafo",
        "cap_ai": "AI na ɛtwerɛe, na wɔde nsɛm a model no de maa no hwɛɛ mu.",
        "cap_std": "Afotuo a wɔde model no nsɛm na ɛyɛe.",
        "cap_limit": "AI afotuo a wotumi nya wɔ eyi mu ayɛ ma; wɔde ahyɛ ase afotuo no na ɛda adi.",
        "notes": "Nkyerɛkyerɛ a wɔde dii dwuma", "download": "Twe afotuo no (PDF)",
        "disclaimer": "Eyi yɛ nsɛm a ɛboa wɔ gyinae mu, ɛnyɛ bɔhyɛ. Bisa kuayɛ ho adwumayɛfo a wɔwɔ wo mpɔtam hɔ.",
        "listen": "Tie afotuo no", "stop": "Gyae", "voice": "Nne",
        "voice_title": "Ka wo afuo no tebea (Twi)",
        "voice_record": "Pia mikrofon no, kasa Twi, na afei pia gyae",
        "voice_understand": "Te me nne no ase", "voice_heard": "Nea yɛtee (Twi)", "voice_english": "Wɔ Borɔfo kasa mu",
        "voice_check": "Hwɛ nsɛm a ɛwɔ ase ha, siesie nea ɛnteɛ biara, na afei pia **Hwɛ nnɔbae a ɛbɛba**.",
        "voice_missing": "Yɛantee: {items}", "voice_estimated": "Yɛde wo nsɛm susuu: {items}",
    },
}

DISCLAIMER = {
    "en": "This is decision support based on a statistical model, not a guarantee. Check with your local agricultural extension officer.",
    "tw": "Eyi yɛ nsɛm a ɛboa wɔ gyinae mu a model bi si so, ɛnyɛ bɔhyɛ. Bisa kuayɛ ho adwumayɛfo a wɔwɔ wo mpɔtam hɔ.",
}

# ------------------------------------------------------------------ words used inside the advice
RISK = {"en": {"High": "High", "Moderate": "Moderate", "Low": "Low"}, "tw": {"High": "kɛse", "Moderate": "ntam", "Low": "ketewa"}}
CROP_TW = {"Maize": "aburo", "Rice": "ɛmo", "Cotton": "cotton", "Soybean": "soya", "Wheat": "wheat", "Barley": "barley"}
EFFECT_TW = {"raises": "ma nnɔbae no kɔ soro", "lowers": "ma nnɔbae no so tew", "has little effect on": "nni nnɔbae no so mfaso kɛse"}
SCENARIO_TW = {
    "Start irrigation": "Fa nsuo gu afuo no so",
    "Apply fertiliser": "Fa fɛtɛlaeza to so",
    "Irrigation and fertiliser": "Fa nsuo ne fɛtɛlaeza",
    "Rainfall 20% lower": "Osu a ɛtɔ so tew 20%",
    "Severe dry spell (rainfall 40% lower)": "Osu ntɔ bere tenten (osu a ɛtɔ so tew 40%)",
    "Rainfall 20% higher": "Osu a ɛtɔ kɔ soro 20%",
}
PDF = {
    "en": {"title": "AgriYield: Farm Advisory", "date": "Date", "inputs": "Farm inputs", "prediction": "Prediction",
           "cols": ["Crop", "Rainfall (mm)", "Temperature (C)", "Fertiliser", "Irrigation"], "yes": "Yes", "no": "No",
           "expected": "Expected yield", "range": "{p}% range", "low": "Chance of low yield (<{t} t/ha)", "risk": "Risk level",
           "drivers": "What drives this yield (compared with a typical farm)", "factor": "Factor", "effect": "Effect on yield (t/ha)",
           "whatif": "What-if scenarios", "scen_cols": ["Scenario", "Expected yield (t/ha)", "Change"], "advice": "Advice",
           "ai": " (AI-generated)", "note": "Prototype trained on a synthetic dataset; not specific to Ghana.", "unit": "t/ha"},
    "tw": {"title": "AgriYield: Afotuo ma Kuayɛfo", "date": "Da", "inputs": "Afuo no tebea", "prediction": "Nea yɛhwɛ kwan",
           "cols": ["Nnɔbae", "Osu a ɛtɔ (mm)", "Ɔhyew (C)", "Fɛtɛlaeza", "Nsuo"], "yes": "Aane", "no": "Daabi",
           "expected": "Nnɔbae a yɛhwɛ kwan", "range": "Ntam ({p}%)", "low": "Sɛ nnɔbae bɛba fam (ɛnnu {t} tɔn)", "risk": "Asiane",
           "drivers": "Nea ɛka nnɔbae no (sɛ yɛde toto afuo a ɛtaa yɛ ho a)", "factor": "Ade no", "effect": "Nea ɛka nnɔbae no (tɔn/hɛkta)",
           "whatif": "Sɛ yɛsesa biribi a", "scen_cols": ["Sɛ wɔyɛ", "Nnɔbae (tɔn/hɛkta)", "Nsakrae"], "advice": "Afotuo",
           "ai": " (AI na ɛtwerɛe)", "note": "Model yi wɔde data a wɔayɛ na ɛtetee no; ɛnyɛ Ghana nkoaa ho.", "unit": "tɔn/hɛkta"},
}


def t(lang: str, key: str, **kw) -> str:
    s = UI.get(lang, UI["en"]).get(key) or UI["en"][key]
    return s.format(**kw) if kw else s


def risk_text(lang, level): return RISK[lang][level]
def scenario_name(lang, name): return SCENARIO_TW.get(name, name) if lang == "tw" else name


def driver_label(lang: str, d: dict) -> str:
    """Name of one factor for charts and tables, e.g. 'Rainfall (250 mm)' or 'Osu tɔ (250 mm)'."""
    if lang != "tw":
        return d["label"]
    f, x = d["feature"], d["value"]
    return {"Rainfall_mm": f"Osu a ɛtɔ ({x:.0f} mm)", "Temperature_Celsius": f"Ɔhyew ({x:.0f} C)",
            "Fertilizer_Used": "Fɛtɛlaeza a wɔde too so" if x >= 0.5 else "Fɛtɛlaeza a wɔammfa antɔ so",
            "Irrigation_Used": "Nsuo a wɔde guu so" if x >= 0.5 else "Nsuo a wɔammfa angu so"}[f]


def twi_template_advice(payload: dict) -> str:
    """Standard advice in Twi, built only from the numbers in the payload."""
    i = payload["inputs"]
    crop = CROP_TW.get(i["crop"], i["crop"])
    lines = [f"Nea yɛhwɛ kwan ma {crop}: ɛbɛyɛ {payload['expected']} tɔn wɔ hɛkta biara so (ntam a ɛyɛ {payload['interval_level']}%: "
             f"{payload['low']} kosi {payload['high']} tɔn). Sɛ nnɔbae no bɛba fam sen {payload['low_yield_threshold']} tɔn: {payload['p_low_pct']}%. "
             f"Asiane no yɛ {RISK['tw'][payload['risk']]}.", ""]
    why = [f"{driver_label('tw', d)} {EFFECT_TW[d['effect']]} ({d['shap']:+.2f} tɔn)" for d in payload["drivers"][:3]]
    lines += ["Nea enti: " + "; ".join(why) + ".", ""]
    helpful = sorted((s for s in payload["scenarios"] if s["delta"] > 0.1), key=lambda s: -s["delta"])
    if helpful:
        acts = [f"{scenario_name('tw', s['name'])} (nnɔbae no bɛkɔ soro {s['delta']:+.2f} tɔn)" for s in helpful[:2]]
        lines.append("Nea wobɛtumi ayɛ: " + "; ".join(acts) + ".")
    else:
        lines.append(f"Nea wobɛtumi ayɛ: {driver_label('tw', payload['drivers'][0])} na ɛka nnɔbae no kɛse; hwɛ no yiye na bisa kuayɛ ho adwumayɛfo.")
    drop = [s for s in payload["scenarios"] if s["delta"] < -0.3]
    if drop:
        worst = min(drop, key=lambda s: s["delta"])
        lines.append(f"Hwɛ yiye: {scenario_name('tw', worst['name'])} ({worst['delta']:+.2f} tɔn).")
    for _ in payload["warnings"]:
        lines.append("Kae: nsɛm a woato hɔ no bi ka ho a model no ansua, enti nea yɛkyerɛ no yɛ akwansrɛ.")
    lines += ["", DISCLAIMER["tw"]]
    return "\n".join(lines)


def twi_speech_script(payload: dict) -> str:
    """A short Twi script for the speaker (the full written advice is too long and full of symbols to read aloud)."""
    i = payload["inputs"]
    crop = CROP_TW.get(i["crop"], i["crop"])
    parts = [f"Nea yɛhwɛ kwan ma {crop}: ɛbɛyɛ {payload['expected']} tɔn wɔ hɛkta biara so.",
             f"Sɛ nnɔbae no bɛba fam: {payload['p_low_pct']}%. Asiane no yɛ {RISK['tw'][payload['risk']]}.",
             f"Nea ɛka nnɔbae no kɛse ne: {driver_label('tw', payload['drivers'][0])}."]
    helpful = sorted((s for s in payload["scenarios"] if s["delta"] > 0.1), key=lambda s: -s["delta"])
    if helpful:
        parts.append(f"Nea wobɛtumi ayɛ: {scenario_name('tw', helpful[0]['name'])}.")
    parts.append("Bisa kuayɛ ho adwumayɛfo a wɔwɔ wo mpɔtam hɔ.")
    return " ".join(parts)
