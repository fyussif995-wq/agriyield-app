"""SHAP explanations: how much each input raised or lowered this farm's yield versus a typical farm.

Uses LightGBM's built-in TreeSHAP (predict with pred_contrib=True), which gives the same exact SHAP values as the
`shap` package's TreeExplainer but needs no extra library, so it also runs on a small hosting service.
"""
from . import config as C


def explain_row(bundle, row) -> dict:
    """row: one-row DataFrame with C.FEATURES. Returns base value, per-feature SHAP values (t/ha) sorted by size."""
    X = row[C.FEATURES]
    contrib = bundle["mean_model"].booster_.predict(X, pred_contrib=True)[0]     # features..., then the base value
    base, vals = float(contrib[-1]), contrib[:-1]
    drivers = []
    for f, v, x in zip(C.FEATURES, vals, X.iloc[0]):
        label = C.STATE_LABELS[f][int(x)] if f in C.STATE_LABELS else f"{C.FEATURE_LABELS[f]} ({x:.0f} {C.UNITS[f]})"
        drivers.append({"feature": f, "name": C.FEATURE_LABELS[f], "label": label, "value": float(x), "shap": float(v),
                        "effect": "raises" if v > 0.02 else "lowers" if v < -0.02 else "has little effect on"})
    drivers.sort(key=lambda d: abs(d["shap"]), reverse=True)
    return {"base_value": base, "drivers": drivers}
