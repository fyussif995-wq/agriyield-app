# API reference

Start the API from the project root: `uvicorn api.main:app` (or `python run_demo.py`). Interactive docs: http://127.0.0.1:8000/docs

All POST endpoints take the same farm description:

```json
{"crop": "Maize", "rainfall_mm": 300, "temperature_celsius": 28, "fertilizer_used": false, "irrigation_used": false}
```
`crop` is one of Maize, Rice, Cotton, Soybean, Wheat, Barley. Invalid input returns HTTP 422.

| Endpoint | Method | What it returns |
|---|---|---|
| `/health` | GET | `status`, `model_loaded`, `llm_configured`, training size and test metrics |
| `/predict` | POST | `expected`, `low`, `high` (t/ha, 90% range), `p_low` (probability of yield below 3.0 t/ha), `risk` (Low, Moderate, High), `typical_yield`, `drivers` (SHAP effects, largest first), `warnings` |
| `/whatif` | POST | `base`, `scenarios` (each with `expected`, `delta`, `p_low`) and `rainfall_curve`. Optional `scenarios`: `{"Wet year": {"rainfall_mm": 800}}` |
| `/advise?use_llm=true` | POST | `payload` (all facts) and `advice` (`text`, `source` = `llm` or `template`, `guardrail_problems`, `sources`) |
| `/report` | POST | One-page PDF advisory |

Example `/predict` response (shortened):

```json
{"expected": 2.28, "low": 1.49, "high": 3.25, "p_low": 0.91, "risk": "High",
 "drivers": [{"feature": "Rainfall_mm", "label": "Rainfall (350 mm)", "shap": -1.1, "effect": "lowers"}], "warnings": []}
```

**Advisor guardrails:** the LLM sees only the facts and retrieved notes; every number in its answer must come from them; the answer must mention the main driver; otherwise the standard template advice is returned.
