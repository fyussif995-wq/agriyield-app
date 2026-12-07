"""Shared settings. Everything that other modules need to agree on lives here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_CSV = ROOT / "data" / "raw_data" / "crop_yield.csv"
MODEL_PATH = ROOT / "models" / "model_bundle.json"      # portable text format, safe to commit and host
KB_DIR = ROOT / "knowledge_base"

TARGET = "Yield_tons_per_hectare"
FEATURES = ["Rainfall_mm", "Temperature_Celsius", "Fertilizer_Used", "Irrigation_Used"]
LOW_YIELD_THRESHOLD = 3.0        # t/ha: below this a farm counts as "low yield"
INTERVAL_LEVEL = 0.90            # prediction range covers about 90% of outcomes
RANDOM_STATE = 42

# Ranges seen in the training data; predictions outside them are extrapolation
TRAIN_RANGES = {"Rainfall_mm": (100.0, 1000.0), "Temperature_Celsius": (15.0, 40.0)}

CROPS = ["Maize", "Rice", "Cotton", "Soybean", "Wheat", "Barley"]

FEATURE_LABELS = {
    "Rainfall_mm": "Rainfall",
    "Temperature_Celsius": "Temperature",
    "Fertilizer_Used": "Fertiliser use",
    "Irrigation_Used": "Irrigation",
}

# Wording for yes/no inputs, so explanations read naturally ("No fertiliser lowers yield")
STATE_LABELS = {"Fertilizer_Used": ("No fertiliser", "Fertiliser applied"), "Irrigation_Used": ("No irrigation", "Irrigation used")}
UNITS = {"Rainfall_mm": "mm", "Temperature_Celsius": "C"}
