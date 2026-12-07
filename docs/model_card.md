# Model card: AgriYield yield models (v1.0)

**Intended use:** decision support for estimating crop yield, its uncertainty and the factors behind it. A prototype for a university project; **not** for real farm or financial decisions.

**Data:** `crop_yield.csv`, 999,769 rows after cleaning. It appears synthetic: no year or district, not Ghana-specific, and crop, region, soil and weather have no effect on yield. Models were trained on a 60/20/20 train/calibration/test split (a 300,000-row sample in the reported run).

**Inputs:** rainfall (mm), temperature (C), fertiliser used, irrigation used.

**Models (LightGBM)**
- Expected yield: monotonic in rainfall, fertiliser and irrigation.
- 90% range: quantile regression (5th and 95th percentiles) widened by conformal calibration.
- Low-yield risk (yield below 3.0 t/ha): classifier, probability threshold chosen on F2 (recall counts twice as much as precision).
- Explanations: SHAP (TreeExplainer).

**Results on the held-out test set (one run; yours may differ slightly)**

| Measure | Value |
|---|---|
| R² | 0.912 |
| RMSE / MAE | 0.50 / 0.40 t/ha |
| 90% range coverage | 89.9% (mean width 1.65 t/ha) |
| Low-yield classifier: accuracy / recall / precision / F2 / ROC-AUC | 0.90 / 0.96 / 0.66 / 0.88 / 0.98 |
| Confusion matrix (60,000 test farms) | 43,952 true negatives, 5,278 false positives, 475 false negatives, 10,295 true positives |

Linear Regression, Random Forest and XGBoost reach about the same accuracy on this dataset.

**Limitations**
- Synthetic, non-Ghana data: results are not findings about real farms.
- Valid only inside the training ranges (rainfall 100 to 1000 mm, temperature 15 to 40 C); the API warns when inputs are outside.
- Random-split validation suits this dataset; real data needs validation that holds out whole years or regions.
- The low-yield threshold (3.0 t/ha) is arbitrary for this dataset.
- Advisor notes are short starter notes and must be replaced with official crop guides.

**Planned improvements:** retrain on real Ghana yield data with CHIRPS rainfall, NASA POWER temperature and SoilGrids soil features; add crop, region and soil as features; test the advisor with extension officers.
