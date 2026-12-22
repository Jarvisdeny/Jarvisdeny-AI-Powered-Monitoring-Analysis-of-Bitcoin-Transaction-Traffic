"""Configurable System & Risk Scoring Thresholds API routes."""

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.database import COLLECTION_SETTINGS
from app.dependencies import get_current_user, get_db
from app.schemas.common import RiskThresholdsUpdateRequest
from app.services.risk_service import risk_config

router = APIRouter(
    prefix="/api/settings",
    tags=["Settings"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/thresholds")
def get_thresholds(db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Return current risk-scoring thresholds."""
    saved = db[COLLECTION_SETTINGS].find_one({"key": "risk_thresholds"}, {"_id": 0})
    if saved and "value" in saved:
        try:
            risk_config.update(saved["value"])
        except ValueError:
            pass
    return risk_config.to_dict()


@router.put("/thresholds")
def update_thresholds(
    payload: RiskThresholdsUpdateRequest,
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Update configurable risk scoring thresholds and persist to MongoDB."""
    try:
        updated = risk_config.update(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    db[COLLECTION_SETTINGS].update_one(
        {"key": "risk_thresholds"},
        {"$set": {"key": "risk_thresholds", "value": updated}},
        upsert=True,
    )
    return {"message": "Risk thresholds updated.", "thresholds": updated}
