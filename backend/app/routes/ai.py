"""Module 5 & 6: AI Anomaly Detection & Risk Scoring API routes."""

from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.database import COLLECTION_MODEL_METADATA, COLLECTION_TRANSACTIONS
from app.dependencies import get_current_user, get_db
from app.ml.detector import anomaly_detector
from app.ml.preprocessor import extract_transaction_features
from app.schemas.ai import (
    ModelMetricsResponse,
    ModelStatusResponse,
    PredictTransactionRequest,
    PredictTransactionResponse,
    TrainModelRequest,
)
from app.services.risk_service import calculate_risk_score, risk_config
from app.utils.security import rate_limit_ml

router = APIRouter(
    prefix="/api/ai",
    tags=["AI Anomaly Detection"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/train", dependencies=[Depends(rate_limit_ml)])
def train_model(payload: TrainModelRequest, db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Train the Isolation Forest model and store evaluation metadata."""
    db_txs = []
    if payload.use_database_history or payload.dataset_source == "database":
        db_txs = list(db[COLLECTION_TRANSACTIONS].find({}, {"_id": 0}).limit(5000))

    try:
        metadata, metrics = anomaly_detector.train(
            db_transactions=db_txs,
            dataset_source=payload.dataset_source,
            contamination=payload.contamination,
            n_estimators=payload.n_estimators,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    db[COLLECTION_MODEL_METADATA].insert_one(
        {
            **metadata,
            "metrics": metrics,
            "created_at": datetime.now(timezone.utc),
        }
    )

    return {
        "message": "Isolation Forest model trained and saved successfully.",
        "status": metadata,
        "metrics": metrics,
    }


@router.post("/predict", response_model=PredictTransactionResponse, dependencies=[Depends(rate_limit_ml)])
def predict_transaction(payload: PredictTransactionRequest) -> Dict[str, Any]:
    """Preprocess transaction features, run AI anomaly detection, and compute risk score."""
    raw_dict = payload.model_dump()
    if raw_dict.get("amount_btc") is None and raw_dict.get("amount_satoshis") is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either 'amount_btc' or 'amount_satoshis'.",
        )

    try:
        features = extract_transaction_features(raw_dict)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    ai_result = anomaly_detector.predict(features)
    risk_result = calculate_risk_score(features, ai_result, risk_config)

    return {
        "prediction": ai_result["prediction"],
        "anomaly_score": ai_result["anomaly_score"],
        "used_fallback": ai_result["used_fallback"],
        "fallback_reason": ai_result.get("fallback_reason"),
        "risk_score": risk_result["risk_score"],
        "risk_level": risk_result["risk_level"],
        "risk_reasons": risk_result["reasons"],
        "disclaimer": (
            "Unsupervised anomaly scores identify statistical deviations from typical transaction "
            "traffic. They do not confirm fraud, money laundering, or criminal intent."
        ),
        "extracted_features": features,
    }


@router.get("/status", response_model=ModelStatusResponse)
def get_model_status() -> Dict[str, Any]:
    """Return current Isolation Forest model training status."""
    return anomaly_detector.metadata


@router.get("/metrics", response_model=ModelMetricsResponse)
def get_model_metrics() -> Dict[str, Any]:
    """Return evaluation metrics from the latest held-out test split."""
    return anomaly_detector.metrics
