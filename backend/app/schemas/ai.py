"""AI / Machine Learning schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TrainModelRequest(BaseModel):
    contamination: float = Field(default=0.08, gt=0.001, le=0.4)
    n_estimators: int = Field(default=150, ge=50, le=500)
    use_database_history: bool = True
    dataset_source: str = Field(default="hybrid", pattern=r"^(hybrid|benchmark|database)$")


class PredictTransactionRequest(BaseModel):
    amount_btc: Optional[float] = Field(default=None, ge=0.0)
    amount_satoshis: Optional[int] = Field(default=None, ge=0)
    fee_satoshis: int = Field(..., ge=0)
    vsize: int = Field(..., gt=0)
    input_count: int = Field(..., ge=1)
    output_count: int = Field(..., ge=1)
    tx_age_seconds: Optional[float] = Field(default=None, ge=0.0)
    address_tx_count: Optional[int] = Field(default=None, ge=0)


class PredictTransactionResponse(BaseModel):
    prediction: str
    anomaly_score: float
    used_fallback: bool
    fallback_reason: Optional[str] = None
    risk_score: int
    risk_level: str
    risk_reasons: List[str]
    disclaimer: str
    extracted_features: Dict[str, Any]


class ModelStatusResponse(BaseModel):
    model_loaded: bool
    model_type: str
    training_samples: int
    contamination: float
    n_estimators: int
    feature_names: List[str]
    trained_at: Optional[datetime] = None
    dataset_source: Optional[str] = None
    minimum_samples_required: int


class ModelMetricsResponse(BaseModel):
    available: bool
    evaluation_type: str
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1_score: Optional[float] = None
    accuracy: Optional[float] = None
    confusion_matrix: Optional[List[List[int]]] = None
    test_samples: int = 0
    notes: str
    evaluated_at: Optional[datetime] = None
