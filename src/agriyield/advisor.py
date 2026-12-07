"""AI Farm Advisor.

Pipeline:  prediction + SHAP drivers + what-if results  ->  grounded prompt (with crop-guide snippets)
           ->  LLM  ->  guardrail checks  ->  plain-language advice

Guardrails
  1. The LLM only sees the facts in the payload and the retrieved knowledge-base snippets.
  2. Every number in the advice must come from the payload or the snippets (no invented figures).
  3. The advice must mention the main yield driver, so each recommendation is traceable to evidence.
  4. If there is no API key, the call fails, or a check fails, a deterministic template answer is returned instead.
Responses are cached, so the same inputs never call the LLM twice.
"""
import hashlib
import json
import os
import re
from functools import lru_cache

from . import config as C
from .explain import explain_row
from . import i18n
from .modeling import predict, risk_level, row_frame
from .scenarios import predict_scenarios, standard_scenarios, range_warnings

try:                                         # optional: read ANTHROPIC_API_KEY from a .env file
    from dotenv import load_dotenv
    load_dotenv(C.ROOT / ".env")
except Exception:
    pass

DISCLAIMER = "This is decision support based on a statistical model, not a guarantee. Check with your local agricultural extension officer."

SYSTEM_PROMPT = f"""You are the AgriYield Farm Advisor. You explain a crop yield prediction to a farmer or extension officer in clear, simple English.
Rules you must follow:
- Use ONLY the facts in the FACTS block and the NOTES block. Do not add other numbers, prices, chemical products or doses.
- Every recommendation must name the factor behind it (for example rainfall, irrigation, fertiliser, temperature).
- Do not promise a result. Mention the yield range so the person knows the estimate is uncertain.
- Write at most 170 words in three short parts: "What we expect", "Why", "What you can do".
- End with exactly this sentence: {DISCLAIMER}"""


SYSTEM_PROMPT_TW = f"""You are the AgriYield Farm Advisor. Explain a crop yield prediction to a farmer in simple Akan (Twi).
Rules you must follow:
- Write in Twi only (Asante dialect), in short, simple sentences a farmer would understand. Keep every number exactly as given in the FACTS.
- Use ONLY the facts in the FACTS block and the NOTES block (they are written in English; translate their meaning). Do not add other numbers, prices, chemical products or doses.
- Every recommendation must name the factor behind it: osu (rain), nsuo (water/irrigation), fɛtɛlaeza (fertiliser) or ɔhyew (heat).
- Do not promise a result. Mention the yield range so the person knows the estimate is uncertain. Yield is measured in tɔn (tonnes) per hɛkta (hectare).
- Write at most 170 words in three short parts: "Nea yɛhwɛ kwan", "Nea enti", "Nea wobɛtumi ayɛ".
- End with exactly this sentence: {i18n.DISCLAIMER['tw']}"""


# ---------- knowledge base ----------
@lru_cache(maxsize=1)
def load_kb():
    chunks = []
    for f in sorted(C.KB_DIR.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        for part in re.split(r"^## ", text, flags=re.M)[1:]:
            lines = part.strip().splitlines()
            tags = []
            for ln in lines[1:3]:
                if ln.lower().startswith("tags:"):
                    tags = [t.strip().lower() for t in ln[5:].split(",")]
            body = " ".join(l for l in lines[1:] if not l.lower().startswith("tags:")).strip()
            chunks.append({"source": f.name, "title": lines[0].strip(), "tags": tags, "text": body})
    return chunks


def retrieve(payload: dict, k=4):
    """Pick the snippets that match this farm: its crop and the problems/levers that apply."""
    want = {f"crop:{payload['inputs']['crop'].lower()}", "general", "uncertainty"}
    i = payload["inputs"]
    if i["rainfall_mm"] < 300: want |= {"low rainfall", "dry spell", "drought"}
    if i["rainfall_mm"] > 800: want |= {"high rainfall", "waterlogging"}
    if not i["irrigation_used"]: want |= {"irrigation", "water"}
    if not i["fertilizer_used"]: want |= {"fertiliser", "nutrients"}
    if i["temperature_celsius"] > 32: want |= {"temperature", "heat"}
    top = payload["drivers"][0]["feature"]
    want |= {"Rainfall_mm": {"low rainfall"}, "Irrigation_Used": {"irrigation"}, "Fertilizer_Used": {"fertiliser"}, "Temperature_Celsius": {"temperature"}}[top]
    kb = load_kb()
    crop_notes = [c for c in kb if f"crop:{payload['inputs']['crop'].lower()}" in c["tags"]]     # always include the crop's own note
    others = sorted((c for c in kb if c not in crop_notes and want & set(c["tags"])), key=lambda c: -len(want & set(c["tags"])))
    return (crop_notes + others)[:k]


# ---------- payload ----------
def build_payload(bundle, crop, rainfall_mm, temperature_celsius, fertilizer_used, irrigation_used) -> dict:
    inputs = {"crop": crop, "rainfall_mm": float(rainfall_mm), "temperature_celsius": float(temperature_celsius),
              "fertilizer_used": bool(fertilizer_used), "irrigation_used": bool(irrigation_used)}
    row = row_frame(rainfall_mm, temperature_celsius, fertilizer_used, irrigation_used)
    p = predict(bundle, row)
    expl = explain_row(bundle, row)
    sc = predict_scenarios(bundle, inputs, standard_scenarios(inputs))["scenarios"]
    p_low = float(p["p_low"][0])
    return {"inputs": inputs, "expected": round(float(p["expected"][0]), 2), "low": round(float(p["low"][0]), 2),
            "high": round(float(p["high"][0]), 2), "interval_level": int(C.INTERVAL_LEVEL * 100),
            "p_low": round(p_low, 2), "p_low_pct": int(round(p_low * 100)), "low_yield_threshold": C.LOW_YIELD_THRESHOLD,
            "risk": risk_level(p_low, bundle["risk_threshold"]), "typical_yield": round(expl["base_value"], 2),
            "drivers": [{**d, "shap": round(d["shap"], 2), "value": round(d["value"], 1)} for d in expl["drivers"]],
            "scenarios": [{"name": s["name"], "expected": round(s["expected"], 2), "delta": round(s["delta"], 2)} for s in sc],
            "warnings": range_warnings(inputs)}


# ---------- guardrails ----------
_NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")


def _numbers(text: str):
    return [float(x) for x in _NUM.findall(text.replace(",", ""))]


def allowed_numbers(payload: dict, chunks) -> set:
    nums = {payload["expected"], payload["low"], payload["high"], payload["interval_level"], payload["p_low"], payload["p_low_pct"],
            payload["low_yield_threshold"], payload["typical_yield"]}
    i = payload["inputs"]
    nums |= {i["rainfall_mm"], i["temperature_celsius"], round(i["rainfall_mm"]), round(i["temperature_celsius"])}
    for d in payload["drivers"]:
        nums |= {d["shap"], abs(d["shap"]), d["value"]}
    for s in payload["scenarios"]:
        nums |= {s["expected"], s["delta"], abs(s["delta"])} | set(_numbers(s["name"]))      # e.g. "Rainfall 20% lower"
    for c in chunks:
        nums |= set(_numbers(c["text"]))
    nums |= set(_numbers(DISCLAIMER)) | set(_numbers(i18n.DISCLAIMER["tw"]))
    return nums


def check_guardrails(text: str, payload: dict, chunks, lang: str = "en") -> list:
    """Return a list of problems (empty list = passed)."""
    problems = []
    allowed = allowed_numbers(payload, chunks)
    # strip list markers such as "1." at the start of a line, then ignore small whole numbers (counts, "3 parts")
    clean = re.sub(r"^\s*\d+[.)]\s", "", text, flags=re.M)
    for n in _numbers(clean):
        if n == int(n) and n <= 10:
            continue
        if not any(abs(n - a) <= 0.051 + 0.0 * a for a in allowed):
            problems.append(f"number {n:g} is not in the facts")
    keywords = {"Rainfall_mm": ["rain", "osu"], "Irrigation_Used": ["irrigat", "water", "nsuo"], "Fertilizer_Used": ["fertili", "fɛtɛlaeza"],
                "Temperature_Celsius": ["temperature", "heat", "ɔhyew"]}
    if not any(k in text.lower() for k in keywords[payload["drivers"][0]["feature"]]):
        problems.append("main yield driver is not mentioned")
    if i18n.DISCLAIMER[lang][:25].lower() not in text.lower():
        problems.append("disclaimer missing")
    return problems


# ---------- text generation ----------
def template_advice(payload: dict) -> str:
    """Deterministic advice built only from the payload (used when the LLM is unavailable or fails a check)."""
    i, d0 = payload["inputs"], payload["drivers"][0]
    lines = [f"What we expect: about {payload['expected']} t/ha for {i['crop'].lower()} (a {payload['interval_level']}% range of {payload['low']} to {payload['high']} t/ha). "
             f"Chance of a low yield (below {payload['low_yield_threshold']} t/ha): {payload['p_low_pct']}%. Risk level: {payload['risk']}.", ""]
    why = [f"{d['label']} {d['effect']} yield ({d['shap']:+.2f} t/ha compared with a typical farm)" for d in payload["drivers"][:3]]
    lines += ["Why: " + "; ".join(why) + ".", ""]
    helpful = [s for s in payload["scenarios"] if s["delta"] > 0.1]
    helpful.sort(key=lambda s: -s["delta"])
    if helpful:
        acts = [f"{s['name']} (expected yield about {s['delta']:+.2f} t/ha)" for s in helpful[:2]]
        lines.append("What you can do: " + "; ".join(acts) + ".")
    else:
        lines.append(f"What you can do: {d0['name'].lower()} is the main factor, so keep monitoring it and ask your extension officer how to protect the crop.")
    drop = [s for s in payload["scenarios"] if s["delta"] < -0.3]
    if drop:
        worst = min(drop, key=lambda s: s["delta"])
        lines.append(f"Watch out: {worst['name']} (expected yield about {worst['delta']:+.2f} t/ha).")
    for w in payload["warnings"]:
        lines.append("Note: " + w)
    lines += ["", DISCLAIMER]
    return "\n".join(lines)


def _facts_block(payload: dict, chunks) -> str:
    facts = {k: payload[k] for k in ["inputs", "expected", "low", "high", "interval_level", "p_low_pct", "low_yield_threshold", "risk", "typical_yield", "drivers", "scenarios", "warnings"]}
    notes = "\n".join(f"- {c['title']}: {c['text']}" for c in chunks)
    return f"FACTS (json):\n{json.dumps(facts, indent=1)}\n\nNOTES:\n{notes}"


def llm_configured() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY")) and os.getenv("ADVISOR_ENABLED", "1") != "0"


def call_llm(system: str, user: str) -> str:
    """Call the Anthropic Messages API. Raises on any problem (the caller falls back to the template)."""
    import requests
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=25,
                      headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"},
                      json={"model": os.getenv("ADVISOR_MODEL", "claude-haiku-5-5"), "max_tokens": 600, "temperature": 0.2,
                            "system": system, "messages": [{"role": "user", "content": user}]})
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json()["content"] if b.get("type") == "text").strip()


_cache: dict = {}


def generate_advice(payload: dict, use_llm=True, llm=None, lang: str = "en") -> dict:
    """Return {text, source ('llm' or 'template'), guardrail_problems, sources (knowledge-base titles)}.
    `llm` may be a function (system, user) -> text, used in tests; default is the real API."""
    chunks = retrieve(payload)
    key = hashlib.sha256((json.dumps(payload, sort_keys=True) + str(use_llm) + lang).encode()).hexdigest()
    if llm is None and key in _cache:
        return _cache[key]
    result = {"text": None, "source": "template", "lang": lang, "guardrail_problems": [], "sources": [f"{c['source']}: {c['title']}" for c in chunks]}
    if use_llm and (llm is not None or llm_configured()):
        try:
            text = (llm or call_llm)(SYSTEM_PROMPT_TW if lang == "tw" else SYSTEM_PROMPT, _facts_block(payload, chunks))
            problems = check_guardrails(text, payload, chunks, lang)
            if problems:
                result["guardrail_problems"] = problems
            else:
                result.update(text=text, source="llm")
        except Exception as e:                                   # network, key, quota, timeout ...
            result["guardrail_problems"] = [f"LLM unavailable: {type(e).__name__}"]
    if result["text"] is None:
        result["text"] = i18n.twi_template_advice(payload) if lang == "tw" else template_advice(payload)
    if llm is None:
        _cache[key] = result
    return result
