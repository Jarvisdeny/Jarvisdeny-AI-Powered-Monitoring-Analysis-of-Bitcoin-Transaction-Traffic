"""Module 8: Alert Management API routes."""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app.dependencies import get_current_user, get_db
from app.schemas.common import AlertResponse, AlertStatusUpdateRequest
from app.services.alert_service import get_alert_by_id, list_alerts, update_alert_status

router = APIRouter(
    prefix="/api/alerts",
    tags=["Alerts"],
    dependencies=[Depends(get_current_user)],
)


@router.get("")
def get_alerts(
    status: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """List alerts with pagination and filters."""
    return list_alerts(
        db=db,
        status_filter=status,
        risk_level=risk_level,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/{alert_id}", response_model=AlertResponse)
def get_alert(alert_id: str, db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Retrieve a single alert by its alert_id."""
    return get_alert_by_id(db=db, alert_id=alert_id)


@router.patch("/{alert_id}/status", response_model=AlertResponse)
def patch_alert_status(
    alert_id: str,
    payload: AlertStatusUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> Dict[str, Any]:
    """Acknowledge or resolve an alert."""
    return update_alert_status(
        db=db,
        alert_id=alert_id,
        new_status=payload.status,
        actor_username=current_user["username"],
        notes=payload.notes,
    )
