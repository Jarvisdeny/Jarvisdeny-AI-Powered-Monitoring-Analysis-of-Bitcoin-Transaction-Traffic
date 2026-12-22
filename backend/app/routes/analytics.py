"""Module 9: Analytics Dashboard API routes."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app.dependencies import get_current_user, get_db
from app.services.analytics_service import (
    get_activity_timeline,
    get_analytics_summary,
    get_risk_distribution,
)

router = APIRouter(
    prefix="/api/analytics",
    tags=["Analytics"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/summary")
def analytics_summary(db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Return live dashboard summary KPIs, recent feed, and API status."""
    return get_analytics_summary(db=db)


@router.get("/activity")
def analytics_activity(
    buckets: int = Query(default=24, ge=5, le=100),
    db: Database = Depends(get_db),
) -> Dict[str, List[Dict[str, Any]]]:
    """Return time-series transaction activity for charts."""
    return {"series": get_activity_timeline(db=db, limit_buckets=buckets)}


@router.get("/risk-distribution")
def analytics_risk_distribution(db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Return risk-level and prediction breakdown for distribution charts."""
    return get_risk_distribution(db=db)
