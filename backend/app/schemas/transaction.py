"""Transaction schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TransactionSummaryResponse(BaseModel):
    txid: str
    amount_satoshis: int
    amount_btc: float
    fee_satoshis: int
    fee_rate_sat_vb: float
    vsize: int
    input_count: int
    output_count: int
    confirmed: bool
    status: str
    prediction: str
    anomaly_score: float
    risk_score: int
    risk_level: str
    risk_reasons: List[str] = Field(default_factory=list)
    source: str
    is_demo: bool = False
    tx_timestamp: Optional[datetime] = None
    collected_at: datetime


class TransactionDetailResponse(TransactionSummaryResponse):
    weight: Optional[int] = None
    block_height: Optional[int] = None
    block_time: Optional[int] = None
    inputs_summary: List[Dict[str, Any]] = Field(default_factory=list)
    outputs_summary: List[Dict[str, Any]] = Field(default_factory=list)


class TransactionHistoryResponse(BaseModel):
    items: List[TransactionSummaryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class LiveCollectionResponse(BaseModel):
    status: str
    source: str
    is_demo: bool = False
    fetched_count: int
    inserted_count: int
    duplicate_count: int
    alerts_created: int
    mempool_stats: Dict[str, Any] = Field(default_factory=dict)
    transactions: List[TransactionSummaryResponse] = Field(default_factory=list)
    message: Optional[str] = None
