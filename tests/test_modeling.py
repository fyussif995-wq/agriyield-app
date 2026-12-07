import numpy as np
from agriyield.explain import explain_row
from agriyield.modeling import predict, risk_level, row_frame
from agriyield.scenarios import predict_scenarios, rainfall_curve, standard_scenarios, range_warnings


def test_range_is_ordered_and_covers_about_90_percent(bundle, df):
    p = predict(bundle, df[bundle["features"]])
    assert (p["low"] <= p["expected"]).all() and (p["expected"] <= p["high"]).all()
    assert bundle["metrics"]["interval_coverage"] > 0.85          # held-out coverage near the 90% target


def test_model_beats_mean_baseline(bundle):
    assert bundle["metrics"]["R2"] > 0.8


def test_shap_values_add_up_to_the_prediction(bundle):
    row = row_frame(650, 27, True, False)
    e = explain_row(bundle, row)
    total = e["base_value"] + sum(d["shap"] for d in e["drivers"])
    assert abs(total - float(bundle["mean_model"].predict(row)[0])) < 1e-3


def test_rainfall_is_the_top_driver_for_a_very_dry_farm(bundle):
    e = explain_row(bundle, row_frame(120, 27, False, False))
    assert e["drivers"][0]["feature"] == "Rainfall_mm" and e["drivers"][0]["shap"] < 0


def test_more_inputs_never_lower_yield(bundle):
    base = dict(rainfall_mm=400, temperature_celsius=27, fertilizer_used=False, irrigation_used=False)
    res = predict_scenarios(bundle, base, {"irrigation": {"irrigation_used": True}, "fertiliser": {"fertilizer_used": True}})
    assert all(s["delta"] > 0 for s in res["scenarios"])


def test_rainfall_curve_is_non_decreasing(bundle):
    base = dict(rainfall_mm=500, temperature_celsius=27, fertilizer_used=True, irrigation_used=False)
    ys = [pt["expected"] for pt in rainfall_curve(bundle, base)]
    assert all(b >= a - 1e-9 for a, b in zip(ys, ys[1:]))


def test_dry_farm_without_inputs_is_high_risk_and_wet_farm_with_inputs_is_low(bundle):
    dry = predict(bundle, row_frame(150, 30, False, False))
    wet = predict(bundle, row_frame(900, 28, True, True))
    assert risk_level(float(dry["p_low"][0]), bundle["risk_threshold"]) == "High"
    assert risk_level(float(wet["p_low"][0]), bundle["risk_threshold"]) == "Low"


def test_standard_scenarios_skip_inputs_already_used():
    s = standard_scenarios(dict(rainfall_mm=500, temperature_celsius=27, fertilizer_used=True, irrigation_used=True))
    assert "Start irrigation" not in s and "Apply fertiliser" not in s


def test_out_of_range_inputs_are_flagged():
    assert range_warnings(dict(rainfall_mm=2000, temperature_celsius=27))
    assert not range_warnings(dict(rainfall_mm=500, temperature_celsius=27))


def test_saved_model_loads_back_with_identical_predictions(bundle, df, tmp_path):
    from agriyield.modeling import save_bundle, load_bundle
    f = tmp_path / "m.json"; save_bundle(bundle, f); loaded = load_bundle(f)
    X = df[bundle["features"]].head(500)
    a, b = predict(bundle, X), predict(loaded, X)
    for k in ("expected", "low", "high", "p_low"):
        assert np.allclose(a[k], b[k])
    e1, e2 = explain_row(bundle, row_frame(300, 28, True, False)), explain_row(loaded, row_frame(300, 28, True, False))
    assert abs(e1["base_value"] - e2["base_value"]) < 1e-9


def test_metrics_include_accuracy_and_confusion_matrix(bundle):
    m = bundle["metrics"]
    c = m["confusion"]
    assert 0 < m["clf_accuracy"] <= 1 and m["MSE"] > 0
    assert c["tn"] + c["fp"] + c["fn"] + c["tp"] == m["n_test"]
    assert abs(m["clf_accuracy"] - (c["tn"] + c["tp"]) / m["n_test"]) < 1e-9
