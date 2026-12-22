"""Wallet analysis, alert, analytics, and settings schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class WalletRiskIndicator(BaseModel):
    indicator: str
    severity: str
    detail: str


class WalletAnalysisResponse(BaseModel):
    address: str
    address_type: str
    confirmed_tx_count: int
    unconfirmed_tx_count: int
    total_received_satoshis: int
    total_received_btc: float
    total_spent_satoshis: int
    total_spent_btc: float
    confirmed_balance_satoshis: int
    confirmed_balance_btc: float
    unconfirmed_balance_satoshis: int
    unconfirmed_balance_btc: float
    risk_score: int
    risk_level: str
    risk_indicators: List[WalletRiskIndicator]
    recent_transactions: List[Dict[str, Any]]
    disclaimer: str
    source: str
    is_demo: bool = False
    analyzed_at: datetime


class AlertResponse(BaseModel):
    alert_id: str
    txid: str
    risk_score: int
    risk_level: str
    prediction: str
    reason: str
    amount_btc: float
    status: str
    acknowledged_by: Optional[str] = None
    resolved_by: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class AlertStatusUpdateRequest(BaseModel):
    status: str = Field(..., pattern=r"^(Open|Acknowledged|Resolved)$")
    notes: Optional[str] = Field(default=None, max_length=500)


class RiskThresholdsUpdateRequest(BaseModel):
    risk_low_max: int = Field(..., ge=10, le=60)
    risk_medium_max: int = Field(..., ge=30, le=95)
    high_value_btc_threshold: float = Field(..., gt=0.0, le=100000.0)
    high_fee_rate_threshold: float = Field(..., gt=0.0, le=10000.0)
    alert_risk_threshold: int = Field(..., ge=10, le=99)
    allow_offline_demo_fallback: bool = False
