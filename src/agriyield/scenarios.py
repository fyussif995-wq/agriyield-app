"""What-if simulator: change inputs and see the effect on yield."""
import numpy as np
from . import config as C
from .modeling import predict, row_frame


def _row(inputs: dict):
    return row_frame(inputs["rainfall_mm"], inputs["temperature_celsius"], inputs["fertilizer_used"], inputs["irrigation_used"])


def predict_scenarios(bundle, base: dict, scenarios: dict) -> dict:
    """base: dict(rainfall_mm, temperature_celsius, fertilizer_used, irrigation_used).
    scenarios: {name: {field: new_value}}. Returns base prediction and every scenario with its change in t/ha."""
    b = predict(bundle, _row(base))
    base_exp = float(b["expected"][0])
    out = []
    for name, overrides in scenarios.items():
        s = {**base, **overrides}
        p = predict(bundle, _row(s))
        out.append({"name": name, "inputs": s, "expected": float(p["expected"][0]), "low": float(p["low"][0]),
                    "high": float(p["high"][0]), "p_low": float(p["p_low"][0]), "delta": float(p["expected"][0]) - base_exp})
    return {"base": {"expected": base_exp, "low": float(b["low"][0]), "high": float(b["high"][0]), "p_low": float(b["p_low"][0])},
            "scenarios": out}


def standard_scenarios(base: dict) -> dict:
    """Useful what-ifs for the current farm; scenarios that change nothing are skipped."""
    r = base["rainfall_mm"]
    sc = {}
    if not base["irrigation_used"]: sc["Start irrigation"] = {"irrigation_used": True}
    if not base["fertilizer_used"]: sc["Apply fertiliser"] = {"fertilizer_used": True}
    if not base["irrigation_used"] and not base["fertilizer_used"]:
        sc["Irrigation and fertiliser"] = {"irrigation_used": True, "fertilizer_used": True}
    sc["Rainfall 20% lower"] = {"rainfall_mm": max(C.TRAIN_RANGES["Rainfall_mm"][0], r * 0.8)}
    sc["Severe dry spell (rainfall 40% lower)"] = {"rainfall_mm": max(C.TRAIN_RANGES["Rainfall_mm"][0], r * 0.6)}
    sc["Rainfall 20% higher"] = {"rainfall_mm": min(C.TRAIN_RANGES["Rainfall_mm"][1], r * 1.2)}
    return sc


def rainfall_curve(bundle, base: dict, step=50):
    """Expected yield (with range) across the rainfall values seen in training, other inputs unchanged."""
    lo, hi = C.TRAIN_RANGES["Rainfall_mm"]
    pts = []
    for r in np.arange(lo, hi + 1, step):
        p = predict(bundle, _row({**base, "rainfall_mm": float(r)}))
        pts.append({"rainfall_mm": float(r), "expected": float(p["expected"][0]), "low": float(p["low"][0]), "high": float(p["high"][0])})
    return pts


def range_warnings(inputs: dict) -> list:
    w = []
    lo, hi = C.TRAIN_RANGES["Rainfall_mm"]
    if not lo <= inputs["rainfall_mm"] <= hi:
        w.append(f"Rainfall {inputs['rainfall_mm']:.0f} mm is outside the training range ({lo:.0f} to {hi:.0f} mm); the estimate is an extrapolation.")
    lo, hi = C.TRAIN_RANGES["Temperature_Celsius"]
    if not lo <= inputs["temperature_celsius"] <= hi:
        w.append(f"Temperature {inputs['temperature_celsius']:.0f} C is outside the training range ({lo:.0f} to {hi:.0f} C); the estimate is an extrapolation.")
    return w
