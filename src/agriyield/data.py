"""Loading and cleaning the data, plus a synthetic generator used by the tests."""
import numpy as np
import pandas as pd
from .config import RAW_CSV, TARGET, LOW_YIELD_THRESHOLD


def load_clean(path=RAW_CSV) -> pd.DataFrame:
    """Load crop_yield.csv, drop impossible (negative) yields, convert booleans to 0/1."""
    df = pd.read_csv(path)
    df = df[df[TARGET] >= 0].copy().reset_index(drop=True)
    for c in ("Fertilizer_Used", "Irrigation_Used"):
        df[c] = df[c].astype(int)
    df["Low_Yield"] = (df[TARGET] < LOW_YIELD_THRESHOLD).astype(int)
    return df


def make_synthetic(n=20_000, seed=0) -> pd.DataFrame:
    """Data with the same structure and similar behaviour as crop_yield.csv (for tests and CI,
    so they do not need the 93 MB file)."""
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "Rainfall_mm": rng.uniform(100, 1000, n),
        "Temperature_Celsius": rng.uniform(15, 40, n),
        "Fertilizer_Used": rng.integers(0, 2, n),
        "Irrigation_Used": rng.integers(0, 2, n),
    })
    df[TARGET] = (0.005 * df.Rainfall_mm + 0.02 * df.Temperature_Celsius + 1.5 * df.Fertilizer_Used
                  + 1.2 * df.Irrigation_Used + rng.normal(0, 0.5, n)).clip(lower=0)
    df["Low_Yield"] = (df[TARGET] < LOW_YIELD_THRESHOLD).astype(int)
    return df
