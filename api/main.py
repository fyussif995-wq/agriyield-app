"""AgriYield REST API.

Start it from the project root:   uvicorn api.main:app --reload
Interactive docs:                  http://127.0.0.1:8000/docs
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from typing import Optional
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from agriyield import __version__, config as C
from agriyield.advisor import build_payload, generate_advice, llm_configured
from agriyield.explain import explain_row
from agriyield.modeling import load_bundle, predict, risk_level, row_frame
from agriyield.pdf_report import build_pdf
from agriyield.scenarios import predict_scenarios, rainfall_curve, range_warnings, standard_scenarios

app = FastAPI(title="AgriYield Ghana API", version=__version__,
              description="Crop yield prediction with ranges, SHAP explanations, what-if scenarios and an AI advisor.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_bundle = None


def get_bundle():
    global _bundle
    if _bundle is None:
        try:
            _bundle = load_bundle()
        except FileNotFoundError as e:
            raise HTTPException(503, str(e))
    return _bundle


class FarmInputs(BaseModel):
    crop: str = Field("Maize", examples=["Maize"])
    rainfall_mm: float = Field(..., ge=0, le=3000, examples=[650])
    temperature_celsius: float = Field(..., ge=-10, le=55, examples=[27])
    fertilizer_used: bool = False
    irrigation_used: bool = False

    def validated(self) -> dict:
        if self.crop.title() not in C.CROPS:
            raise HTTPException(422, f"crop must be one of {C.CROPS}")
        return {**self.model_dump(), "crop": self.crop.title()}


class WhatIfRequest(FarmInputs):
    scenarios: Optional[dict] = Field(None, description="Custom scenarios as {name: {field: new_value}}. Default: standard scenarios.")


@app.get("/health")
def health():
    ok, info = True, {}
    try:
        b = get_bundle(); info = {"trained_on_rows": b["n_total"], "metrics": {k: round(v, 4) for k, v in b["metrics"].items() if isinstance(v, float)}}
    except HTTPException:
        ok = False
    return {"status": "ok" if ok else "model_missing", "model_loaded": ok, "version": __version__,
            "llm_configured": llm_configured(), **info}


@app.post("/predict")
def predict_endpoint(inp: FarmInputs, bundle=Depends(get_bundle)):
    i = inp.validated()
    row = row_frame(i["rainfall_mm"], i["temperature_celsius"], i["fertilizer_used"], i["irrigation_used"])
    p = predict(bundle, row)
    e = explain_row(bundle, row)
    p_low = float(p["p_low"][0])
    return {"inputs": i, "expected": round(float(p["expected"][0]), 3), "low": round(float(p["low"][0]), 3), "high": round(float(p["high"][0]), 3),
            "interval_level": C.INTERVAL_LEVEL, "p_low": round(p_low, 3), "risk": risk_level(p_low, bundle["risk_threshold"]),
            "typical_yield": round(e["base_value"], 3), "drivers": e["drivers"], "warnings": range_warnings(i)}


@app.post("/whatif")
def whatif_endpoint(req: WhatIfRequest, bundle=Depends(get_bundle)):
    i = req.validated(); scen = i.pop("scenarios", None)
    base = {k: i[k] for k in ["rainfall_mm", "temperature_celsius", "fertilizer_used", "irrigation_used"]}
    res = predict_scenarios(bundle, base, scen or standard_scenarios(base))
    res["rainfall_curve"] = rainfall_curve(bundle, base)
    return res


@app.post("/advise")
def advise_endpoint(inp: FarmInputs, use_llm: bool = Query(True), lang: str = Query("en", pattern="^(en|tw)$"), bundle=Depends(get_bundle)):
    i = inp.validated()
    payload = build_payload(bundle, i["crop"], i["rainfall_mm"], i["temperature_celsius"], i["fertilizer_used"], i["irrigation_used"])
    return {"payload": payload, "advice": generate_advice(payload, use_llm=use_llm, lang=lang)}


@app.post("/report")
def report_endpoint(inp: FarmInputs, use_llm: bool = Query(True), lang: str = Query("en", pattern="^(en|tw)$"), bundle=Depends(get_bundle)):
    i = inp.validated()
    payload = build_payload(bundle, i["crop"], i["rainfall_mm"], i["temperature_celsius"], i["fertilizer_used"], i["irrigation_used"])
    pdf = build_pdf(payload, generate_advice(payload, use_llm=use_llm, lang=lang), lang)
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=agriyield_advisory.pdf"})
