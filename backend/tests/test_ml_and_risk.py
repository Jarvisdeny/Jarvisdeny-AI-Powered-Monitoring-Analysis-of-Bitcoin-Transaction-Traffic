"""Tests for Module 4, 5, and 6: Preprocessing, Isolation Forest ML, Fallback & Risk Scoring."""

import math
import pytest

from app.ml.preprocessor import extract_transaction_features, preprocess_records
from app.services.risk_service import calculate_risk_score, risk_config


def test_preprocessing_missing_and_invalid_values():
    # Missing optional tx_age_seconds should stay None (NOT assumed zero)
    feats = extract_transaction_features({
        "amount_satoshis": 250_000_000,
        "fee_satoshis": 5000,
        "vsize": 250,
        "input_count": 2,
        "output_count": 2,
    })
    assert feats["amount_btc"] == 2.5
    assert feats["fee_rate_sat_vb"] == 20.0
    assert feats["tx_age_seconds"] is None
    assert feats["address_tx_count"] is None

    # Invalid vsize raises ValueError
    with pytest.raises(ValueError):
        extract_transaction_features({
            "amount_satoshis": 1000,
            "fee_satoshis": 100,
            "vsize": 0,
            "input_count": 1,
            "output_count": 1,
        })

    # Batch deduplication & skipping invalid rows
    df, valid, errors = preprocess_records([
        {"txid": "a" * 64, "amount_satoshis": 100_000, "fee_satoshis": 500, "vsize": 140, "input_count": 1, "output_count": 2},
        {"txid": "a" * 64, "amount_satoshis": 100_000, "fee_satoshis": 500, "vsize": 140, "input_count": 1, "output_count": 2},
        {"txid": "b" * 64, "amount_satoshis": -5, "fee_satoshis": 500, "vsize": 140, "input_count": 1, "output_count": 2},
    ])
    assert len(df) == 1
    assert len(valid) == 1
    assert len(errors) == 1
    assert math.isnan(df.iloc[0]["tx_age_seconds"])


def test_ml_fallback_train_and_predict(client, auth_headers):
    # Before training, predict uses fallback cleanly
    pred_fallback = client.post(
        "/api/ai/predict",
        headers=auth_headers,
        json={"amount_btc": 0.5, "fee_satoshis": 2000, "vsize": 200, "input_count": 1, "output_count": 2},
    )
    assert pred_fallback.status_code == 200
    assert pred_fallback.json()["used_fallback"] is True

    # Database-only training with 0 records rejects with clear error
    bad_train = client.post(
        "/api/ai/train",
        headers=auth_headers,
        json={"dataset_source": "database", "contamination": 0.08, "n_estimators": 100},
    )
    assert bad_train.status_code == 400

    # Benchmark training succeeds and computes Precision, Recall, F1, Confusion Matrix
    good_train = client.post(
        "/api/ai/train",
        headers=auth_headers,
        json={"dataset_source": "benchmark", "contamination": 0.08, "n_estimators": 100},
    )
    assert good_train.status_code == 200
    body = good_train.json()
    assert body["status"]["model_loaded"] is True
    assert body["metrics"]["available"] is True
    assert body["metrics"]["confusion_matrix"] is not None

    # After training, predict uses Isolation Forest (used_fallback == False)
    pred_ml = client.post(
        "/api/ai/predict",
        headers=auth_headers,
        json={"amount_btc": 120.0, "fee_satoshis": 950000, "vsize": 3500, "input_count": 45, "output_count": 2},
    )
    assert pred_ml.status_code == 200
    res = pred_ml.json()
    assert res["used_fallback"] is False
    assert res["prediction"] in ("Normal", "Anomaly")
    assert 0 <= res["risk_score"] <= 100


def test_risk_scoring_amount_alone_not_high_risk():
    # Large BTC amount with normal fee, normal I/O, and Normal AI prediction should NOT be High risk
    features = {
        "amount_btc": 100.0,
        "fee_rate_sat_vb": 8.0,
        "vsize": 220,
        "input_count": 1,
        "output_count": 2,
    }
    ai_normal = {"prediction": "Normal", "anomaly_score": 0.15}
    risk = calculate_risk_score(features, ai_normal, risk_config)
    assert risk["risk_level"] != "High"
    assert risk["risk_score"] < 40
