"""Module 7: Public Bitcoin Wallet Analysis API routes."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.dependencies import get_current_user, get_db
from app.schemas.common import WalletAnalysisResponse
from app.services.mempool_service import MempoolAPIError
from app.services.wallet_service import analyze_wallet_address, get_wallet_transactions

router = APIRouter(
    prefix="/api/wallet",
    tags=["Wallet Analysis"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/{address}", response_model=WalletAnalysisResponse)
def inspect_wallet(address: str, db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Validate and analyze a public Bitcoin wallet address."""
    try:
        return analyze_wallet_address(db=db, address=address)
    except MempoolAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/{address}/transactions")
def inspect_wallet_transactions(address: str) -> Dict[str, Any]:
    """Return recent transactions associated with a public Bitcoin address."""
    try:
        txs: List[Dict[str, Any]] = get_wallet_transactions(address=address)
        return {"address": address.strip(), "count": len(txs), "transactions": txs}
    except MempoolAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
