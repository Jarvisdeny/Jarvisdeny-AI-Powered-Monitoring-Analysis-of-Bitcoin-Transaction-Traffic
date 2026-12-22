"""Pytest fixtures for BitGuard AI backend test suite."""

from pathlib import Path
import sys

from fastapi.testclient import TestClient
import mongomock
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import db_manager
from app.main import app
from app.ml.detector import AnomalyDetector, anomaly_detector
from app.services.risk_service import risk_config
from app.utils.security import auth_rate_limiter, ml_rate_limiter


@pytest.fixture(autouse=True)
def isolated_db_and_state(tmp_path):
    """Provide an isolated mongomock database and clean rate limiters per test."""
    mock_client = mongomock.MongoClient()
    mock_db = mock_client["bitguard_test"]
    db_manager.set_database(mock_db, mock_client)

    auth_rate_limiter.reset()
    ml_rate_limiter.reset()
    risk_config.update({
        "risk_low_max": 34,
        "risk_medium_max": 69,
        "high_value_btc_threshold": 10.0,
        "high_fee_rate_threshold": 100.0,
        "alert_risk_threshold": 60,
        "allow_offline_demo_fallback": False,
    })

    # Redirect global anomaly_detector paths to temp folder so tests don't mutate repo artifacts
    anomaly_detector.model_path = tmp_path / "model.joblib"
    anomaly_detector.metadata_path = tmp_path / "meta.json"
    anomaly_detector.metrics_path = tmp_path / "metrics.json"
    anomaly_detector.pipeline = None
    anomaly_detector.metadata["model_loaded"] = False
    anomaly_detector.metadata["training_samples"] = 0

    yield mock_db

    db_manager.close()


@pytest.fixture
def client():
    """FastAPI TestClient with mongomock backend."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(client):
    """Register and log in a test admin user, returning Authorization headers."""
    client.post(
        "/api/auth/register",
        json={
            "username": "analyst1",
            "email": "analyst1@bitguard.edu",
            "full_name": "Test Analyst",
            "password": "StrongPassword123!",
        },
    )
    login_res = client.post(
        "/api/auth/login",
        json={"email": "analyst1@bitguard.edu", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200, login_res.text
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
