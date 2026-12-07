"""Model training and prediction.

Models (all LightGBM). The mean model and the classifier use monotonic constraints, so more rain,
fertiliser or irrigation can never lower the expected yield or raise the low-yield probability:
  * mean model          - expected yield (t/ha)
  * quantile models     - 5th and 95th percentiles, widened by conformal calibration (CQR) so the
                          90% range really covers about 90% of cases on unseen data
  * low-yield classifier - probability that yield is below 3.0 t/ha, with a risk threshold chosen on F2
"""
import math
import json
import platform
import numpy as np
import pandas as pd
import lightgbm as lgb
import sklearn
from sklearn.metrics import (accuracy_score, confusion_matrix, mean_absolute_error, mean_squared_error, r2_score,
                             precision_score, recall_score, f1_score, fbeta_score, roc_auc_score)
from sklearn.model_selection import train_test_split

from . import config as C

# +1 = prediction may only go up when the feature goes up (order follows C.FEATURES)
MONOTONE = [1, 0, 1, 1]


def _reg(monotone=True, **kw):
    # LightGBM does not allow monotonic constraints with the quantile objective, so the range models use none;
    # conformal calibration (below) is what guarantees their coverage.
    return lgb.LGBMRegressor(n_estimators=kw.pop("n_estimators", 300), learning_rate=0.05, num_leaves=15,
                             min_child_samples=50, monotone_constraints=MONOTONE if monotone else None,
                             random_state=C.RANDOM_STATE, verbose=-1, n_jobs=-1, **kw)


def split_data(df: pd.DataFrame, sample=None) -> dict:
    """60% train / 20% calibration (conformal range + risk threshold) / 20% test, stratified on Low_Yield."""
    if sample and len(df) > sample:
        df = df.sample(sample, random_state=C.RANDOM_STATE)
    X, y, yc = df[C.FEATURES], df[C.TARGET], df["Low_Yield"]
    X_tr, X_rest, y_tr, y_rest, yc_tr, yc_rest = train_test_split(X, y, yc, test_size=0.4, random_state=C.RANDOM_STATE, stratify=yc)
    X_cal, X_te, y_cal, y_te, yc_cal, yc_te = train_test_split(X_rest, y_rest, yc_rest, test_size=0.5, random_state=C.RANDOM_STATE, stratify=yc_rest)
    return dict(X_tr=X_tr, y_tr=y_tr, yc_tr=yc_tr, X_cal=X_cal, y_cal=y_cal, yc_cal=yc_cal, X_te=X_te, y_te=y_te, yc_te=yc_te, n_total=len(df))


def train_bundle(df: pd.DataFrame, n_estimators=300, sample=None) -> dict:
    """Train everything on a dataframe that has C.FEATURES, C.TARGET and Low_Yield."""
    sp = split_data(df, sample)
    X_tr, y_tr, yc_tr = sp["X_tr"], sp["y_tr"], sp["yc_tr"]
    X_cal, y_cal, yc_cal = sp["X_cal"], sp["y_cal"], sp["yc_cal"]
    X_te, y_te, yc_te = sp["X_te"], sp["y_te"], sp["yc_te"]

    a = 1 - C.INTERVAL_LEVEL
    mean_m = _reg(n_estimators=n_estimators).fit(X_tr, y_tr)
    lo_m = _reg(monotone=False, n_estimators=n_estimators, objective="quantile", alpha=a / 2).fit(X_tr, y_tr)
    hi_m = _reg(monotone=False, n_estimators=n_estimators, objective="quantile", alpha=1 - a / 2).fit(X_tr, y_tr)

    # Conformalised quantile regression: widen the range by the amount that makes calibration coverage = level
    lo_c, hi_c = lo_m.predict(X_cal), hi_m.predict(X_cal)
    scores = np.maximum(lo_c - y_cal.values, y_cal.values - hi_c)
    n = len(scores)
    q = float(np.quantile(scores, min(1.0, math.ceil((n + 1) * C.INTERVAL_LEVEL) / n)))

    clf = lgb.LGBMClassifier(n_estimators=n_estimators, learning_rate=0.05, num_leaves=15, min_child_samples=50,
                             monotone_constraints=[-1, 0, -1, -1], random_state=C.RANDOM_STATE, verbose=-1, n_jobs=-1).fit(X_tr, yc_tr)
    p_cal = clf.predict_proba(X_cal)[:, 1]
    grid = np.linspace(0.05, 0.95, 91)
    thr = float(grid[int(np.argmax([fbeta_score(yc_cal, p_cal >= t, beta=2) for t in grid]))])   # F2: recall matters more

    bundle = {"mean_model": mean_m, "lo_model": lo_m, "hi_model": hi_m, "conformal_q": q, "classifier": clf,
              "risk_threshold": thr, "features": C.FEATURES, "n_train": len(X_tr), "n_total": sp["n_total"],
              "versions": {"python": platform.python_version(), "lightgbm": lgb.__version__, "sklearn": sklearn.__version__}}
    bundle["metrics"] = evaluate(bundle, X_te, y_te, yc_te)
    bundle["train_means"] = X_tr.mean().to_dict()
    return bundle


def evaluate(bundle, X, y, yc) -> dict:
    out = predict(bundle, X)
    mse = mean_squared_error(y, out["expected"])
    covered = ((y.values >= out["low"]) & (y.values <= out["high"])).mean()
    flag = out["risk_flag"]
    tn, fp, fn, tp = confusion_matrix(yc, flag).ravel()
    return {"n_test": int(len(X)), "MAE": float(mean_absolute_error(y, out["expected"])), "MSE": float(mse), "RMSE": float(mse ** 0.5),
            "R2": float(r2_score(y, out["expected"])), "interval_level": C.INTERVAL_LEVEL, "interval_coverage": float(covered),
            "mean_interval_width": float((out["high"] - out["low"]).mean()),
            "clf_accuracy": float(accuracy_score(yc, flag)),
            "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
            "clf_precision": float(precision_score(yc, flag, zero_division=0)), "clf_recall": float(recall_score(yc, flag)),
            "clf_f1": float(f1_score(yc, flag)), "clf_f2": float(fbeta_score(yc, flag, beta=2)),
            "clf_roc_auc": float(roc_auc_score(yc, out["p_low"])), "risk_threshold": bundle["risk_threshold"]}


def predict(bundle, X: pd.DataFrame) -> dict:
    """Return arrays: expected, low, high (t/ha), p_low (probability of low yield), risk_flag (bool)."""
    X = X[bundle["features"]]
    exp = np.clip(bundle["mean_model"].predict(X), 0, None)
    q = bundle["conformal_q"]
    lo = np.clip(bundle["lo_model"].predict(X) - q, 0, None)
    hi = bundle["hi_model"].predict(X) + q
    lo, hi = np.minimum(lo, exp), np.maximum(hi, exp)            # keep low <= expected <= high
    p = bundle["classifier"].predict_proba(X)[:, 1]
    return {"expected": exp, "low": lo, "high": hi, "p_low": p, "risk_flag": p >= bundle["risk_threshold"]}


class _Reg:
    """Wraps a LightGBM Booster loaded from text so it behaves like the trained regressor."""
    def __init__(self, booster): self.booster_ = booster
    def predict(self, X): return self.booster_.predict(X)


class _Clf:
    def __init__(self, booster): self.booster_ = booster
    def predict_proba(self, X):
        p = self.booster_.predict(X)
        return np.column_stack([1 - p, p])


def save_bundle(bundle, path=C.MODEL_PATH):
    """Save as JSON with the LightGBM models stored as text. Unlike a pickle file this does not depend on
    the library versions, so the file can be committed to GitHub and loaded on a hosting service."""
    def txt(m): return m.booster_.model_to_string()
    data = {"format": 1, "features": bundle["features"], "conformal_q": bundle["conformal_q"], "risk_threshold": bundle["risk_threshold"],
            "n_train": int(bundle["n_train"]), "n_total": int(bundle["n_total"]), "metrics": bundle["metrics"],
            "train_means": bundle["train_means"], "versions": bundle["versions"],
            "models": {"mean": txt(bundle["mean_model"]), "lo": txt(bundle["lo_model"]), "hi": txt(bundle["hi_model"]), "clf": txt(bundle["classifier"])}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def load_bundle(path=C.MODEL_PATH) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Model file not found at {path}. Run:  python scripts/train.py")
    d = json.loads(path.read_text(encoding="utf-8"))
    boost = {k: lgb.Booster(model_str=v) for k, v in d["models"].items()}
    return {"mean_model": _Reg(boost["mean"]), "lo_model": _Reg(boost["lo"]), "hi_model": _Reg(boost["hi"]), "classifier": _Clf(boost["clf"]),
            "conformal_q": d["conformal_q"], "risk_threshold": d["risk_threshold"], "features": d["features"], "n_train": d["n_train"],
            "n_total": d["n_total"], "metrics": d["metrics"], "train_means": d["train_means"], "versions": d["versions"]}


def row_frame(rainfall_mm, temperature_celsius, fertilizer_used, irrigation_used) -> pd.DataFrame:
    return pd.DataFrame([{"Rainfall_mm": float(rainfall_mm), "Temperature_Celsius": float(temperature_celsius),
                          "Fertilizer_Used": int(bool(fertilizer_used)), "Irrigation_Used": int(bool(irrigation_used))}])


def risk_level(p_low: float, threshold: float) -> str:
    if p_low >= max(0.5, threshold * 1.5): return "High"
    if p_low >= threshold: return "Moderate"
    return "Low"
