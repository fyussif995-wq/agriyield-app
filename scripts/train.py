"""Train the models and save models/model_bundle.json.

    python scripts/train.py                # uses 300,000 rows (about a minute)
    python scripts/train.py --sample 0     # use all rows (a few minutes)
"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agriyield.data import load_clean
from agriyield.modeling import train_bundle, save_bundle
from agriyield.config import RAW_CSV, MODEL_PATH

ap = argparse.ArgumentParser()
ap.add_argument("--sample", type=int, default=300_000, help="rows to train on (0 = all)")
ap.add_argument("--trees", type=int, default=300)
a = ap.parse_args()

if not RAW_CSV.exists():
    sys.exit(f"Data file not found: {RAW_CSV}\nPut crop_yield.csv in data/raw_data/ and run again.")
df = load_clean()
print(f"Loaded {len(df):,} rows")
bundle = train_bundle(df, n_estimators=a.trees, sample=a.sample or None)
save_bundle(bundle)
print("Saved", MODEL_PATH)

m = bundle["metrics"]; c = m["confusion"]
naive = (c["tn"] + c["fp"]) / m["n_test"]
print(f"\nRESULTS ON {m['n_test']:,} TEST FARMS (never seen during training)")
print("\nYield prediction (regression)")
print(f"  MAE   {m['MAE']:.4f} t/ha\n  MSE   {m['MSE']:.4f}\n  RMSE  {m['RMSE']:.4f} t/ha\n  R2    {m['R2']:.4f}")
print(f"\n{int(m['interval_level'] * 100)}% prediction range")
print(f"  Coverage {m['interval_coverage']:.1%} (target {m['interval_level']:.0%}), mean width {m['mean_interval_width']:.2f} t/ha")
print(f"\nLow-yield risk (classification, probability threshold {m['risk_threshold']:.2f})")
print(f"  Accuracy   {m['clf_accuracy']:.4f}   (always guessing 'not low' would score {naive:.4f})")
print(f"  Precision  {m['clf_precision']:.4f}\n  Recall     {m['clf_recall']:.4f}\n  F1         {m['clf_f1']:.4f}\n  F2         {m['clf_f2']:.4f}\n  ROC-AUC    {m['clf_roc_auc']:.4f}")
print("\nConfusion matrix")
print(f"                      predicted not low   predicted low\n  actually not low    {c['tn']:>12,}   {c['fp']:>12,}\n  actually low        {c['fn']:>12,}   {c['tp']:>12,}")
