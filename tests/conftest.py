import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from agriyield.data import make_synthetic
from agriyield.modeling import train_bundle


@pytest.fixture(scope="session")
def df():
    return make_synthetic(20_000, seed=1)


@pytest.fixture(scope="session")
def bundle(df):
    """Small, fast model trained on synthetic data (no 93 MB CSV needed)."""
    return train_bundle(df, n_estimators=80)


@pytest.fixture()
def client(bundle, monkeypatch):
    from fastapi.testclient import TestClient
    import api.main as m
    monkeypatch.setattr(m, "_bundle", bundle)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return TestClient(m.app)
