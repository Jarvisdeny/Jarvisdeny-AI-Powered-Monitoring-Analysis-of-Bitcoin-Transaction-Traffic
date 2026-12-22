"""Module 2 & 3: Bitcoin Transaction Monitoring API routes."""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import DESCENDING
from pymongo.database import Database

from app.database import COLLECTION_TRANSACTIONS
from app.dependencies import get_current_user, get_db
from app.schemas.transaction import (
    LiveCollectionResponse,
    TransactionDetailResponse,
    TransactionHistoryResponse,
)
from app.services.collector_service import collect_live_transactions, fetch_and_store_single_tx
from app.services.mempool_service import MempoolAPIError, mempool_service
from app.utils.btc_validators import is_valid_txid

router = APIRouter(
    prefix="/api/transactions",
    tags=["Transactions"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/live", response_model=LiveCollectionResponse)
def get_live_transactions(
    limit: int = Query(default=10, ge=1, le=25),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Collect and analyze recent public mempool transactions from Mempool.space."""
    try:
        return collect_live_transactions(db=db, limit=limit)
    except MempoolAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/history", response_model=TransactionHistoryResponse)
def get_transaction_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    risk_level: Optional[str] = Query(default=None),
    prediction: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Return paginated historical transactions stored in MongoDB."""
    query: Dict[str, Any] = {}
    if risk_level and risk_level != "All":
        query["risk_level"] = risk_level
    if prediction and prediction != "All":
        query["prediction"] = prediction
    if search:
        query["txid"] = {"$regex": search.strip(), "$options": "i"}

    col = db[COLLECTION_TRANSACTIONS]
    total = col.count_documents(query)
    skip = (page - 1) * page_size
    items = list(
        col.find(query, {"_id": 0}).sort("collected_at", DESCENDING).skip(skip).limit(page_size)
    )
    total_pages = max(1, (total + page_size - 1) // page_size)
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get("/statistics")
def get_transaction_statistics(db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Return aggregate transaction statistics and live Mempool summary when available."""
    col = db[COLLECTION_TRANSACTIONS]
    total = col.count_documents({})
    agg = list(
        col.aggregate([
            {
                "$group": {
                    "_id": None,
                    "total_satoshis": {"$sum": "$amount_satoshis"},
                    "avg_fee_sat": {"$avg": "$fee_satoshis"},
                    "avg_fee_rate": {"$avg": "$fee_rate_sat_vb"},
                    "avg_vsize": {"$avg": "$vsize"},
                    "max_risk_score": {"$max": "$risk_score"},
                }
            }
        ])
    )
    stats = agg[0] if agg else {}
    live_mempool: Dict[str, Any] = {}
    try:
        live_mempool = mempool_service.get_mempool_stats()
    except MempoolAPIError:
        live_mempool = {"status": "unavailable"}

    return {
        "stored_count": total,
        "total_btc": round(int(stats.get("total_satoshis", 0)) / 100_000_000, 8),
        "avg_fee_satoshis": round(float(stats.get("avg_fee_sat", 0.0) or 0.0), 2),
        "avg_fee_rate_sat_vb": round(float(stats.get("avg_fee_rate", 0.0) or 0.0), 2),
        "avg_vsize": round(float(stats.get("avg_vsize", 0.0) or 0.0), 2),
        "max_risk_score": int(stats.get("max_risk_score", 0) or 0),
        "live_mempool": live_mempool,
    }


@router.get("/{txid}", response_model=TransactionDetailResponse)
def get_transaction_by_id(txid: str, db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Look up full transaction details by 64-character hexadecimal txid."""
    clean_txid = txid.strip()
    if not is_valid_txid(clean_txid):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Bitcoin transaction ID. Must be a 64-character hexadecimal string.",
        )
    try:
        doc = fetch_and_store_single_tx(db=db, txid=clean_txid)
    except MempoolAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")
    return doc
