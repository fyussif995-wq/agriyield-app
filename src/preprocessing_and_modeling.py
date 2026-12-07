"""
AgriYield - Crop Yield Prediction: preprocessing and modelling (script version of the notebook).

Run from the project root:
    python src/preprocessing_and_modeling.py
Needs data/raw_data/crop_yield.csv. Writes the cleaned data, results tables and models.
"""
from pathlib import Path
import joblib
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (accuracy_score, f1_score, fbeta_score, mean_absolute_error, mean_squared_error,
                             precision_score, r2_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

RS = 42
TARGET = "Yield_tons_per_hectare"
LOW_THRESHOLD = 3.0                     # yield below this (t/ha) counts as "low yield"
FEATURES = ["Rainfall_mm", "Temperature_Celsius", "Fertilizer_Used", "Irrigation_Used"]
SCALE = ["Rainfall_mm", "Temperature_Celsius"]
MODEL_SAMPLE = 100_000                  # rows used for modelling (raise for a final run)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw_data" / "crop_yield.csv"
PROCESSED = ROOT / "data" / "processed_data"
MODELS = ROOT / "models"


def load_and_clean(path=RAW):
    df = pd.read_csv(path)
    print(f"Raw rows: {len(df):,} | missing: {int(df.isna().sum().sum())} | duplicates: {int(df.duplicated().sum())}")
    negative = int((df[TARGET] < 0).sum())
    df = df[df[TARGET] >= 0].copy().reset_index(drop=True)          # negative yields are impossible
    print(f"Removed {negative} negative-yield rows -> {len(df):,} rows")
    for c in ["Fertilizer_Used", "Irrigation_Used"]:
        df[c] = df[c].astype(int)
    df["Low_Yield"] = (df[TARGET] < LOW_THRESHOLD).astype(int)
    return df


def make_pipeline(model):
    prep = ColumnTransformer([("scale", StandardScaler(), SCALE)], remainder="passthrough")
    return Pipeline([("prep", prep), ("model", model)])


def regression_scores(y, pred):
    mse = mean_squared_error(y, pred)
    return {"MAE": mean_absolute_error(y, pred), "RMSE": mse ** 0.5, "R2": r2_score(y, pred)}


def classification_scores(y, pred, proba):
    return {"Accuracy": accuracy_score(y, pred), "Precision": precision_score(y, pred), "Recall": recall_score(y, pred),
            "F1": f1_score(y, pred), "F2": fbeta_score(y, pred, beta=2), "ROC_AUC": roc_auc_score(y, proba)}


def main():
    df = load_and_clean()
    PROCESSED.mkdir(parents=True, exist_ok=True); MODELS.mkdir(exist_ok=True)
    df.to_csv(PROCESSED / "crop_yield_clean.csv", index=False)

    data = df.sample(MODEL_SAMPLE, random_state=RS)
    X, y_reg, y_clf = data[FEATURES], data[TARGET], data["Low_Yield"]
    X_tr, X_te, yr_tr, yr_te, yc_tr, yc_te = train_test_split(X, y_reg, y_clf, test_size=0.2, random_state=RS, stratify=y_clf)

    reg_models = {"Linear Regression": LinearRegression(),
                  "Decision Tree": DecisionTreeRegressor(max_depth=8, min_samples_leaf=50, random_state=RS),
                  "Random Forest": RandomForestRegressor(n_estimators=100, max_depth=12, min_samples_leaf=50, n_jobs=-1, random_state=RS)}
    clf_models = {"Logistic Regression": LogisticRegression(max_iter=1000, class_weight="balanced"),
                  "Decision Tree": DecisionTreeClassifier(max_depth=5, min_samples_leaf=100, class_weight="balanced", random_state=RS),
                  "Random Forest": RandomForestClassifier(n_estimators=100, max_depth=12, min_samples_leaf=10, class_weight="balanced",
                                                          n_jobs=-1, random_state=RS)}

    reg_rows, reg_fit = [], {}
    for name, m in reg_models.items():
        reg_fit[name] = make_pipeline(clone(m)).fit(X_tr, yr_tr)
        reg_rows.append({"Model": name, **regression_scores(yr_te, reg_fit[name].predict(X_te))})
    reg_table = pd.DataFrame(reg_rows).set_index("Model").round(4)
    print("\nRegression (predict yield, t/ha)\n", reg_table)

    clf_rows, clf_fit = [], {}
    for name, m in clf_models.items():
        clf_fit[name] = make_pipeline(clone(m)).fit(X_tr, yc_tr)
        p = clf_fit[name]
        clf_rows.append({"Model": name, **classification_scores(yc_te, p.predict(X_te), p.predict_proba(X_te)[:, 1])})
    clf_table = pd.DataFrame(clf_rows).set_index("Model").round(4)
    print("\nClassification (low-yield risk, class-weighted)\n", clf_table)

    best_reg, best_clf = reg_table["RMSE"].idxmin(), clf_table["F2"].idxmax()
    joblib.dump(reg_fit[best_reg], MODELS / "yield_regressor.joblib")
    joblib.dump(clf_fit[best_clf], MODELS / "low_yield_classifier.joblib")
    print(f"\nSaved: regressor = {best_reg}, classifier = {best_clf} (models/)")


if __name__ == "__main__":
    main()
