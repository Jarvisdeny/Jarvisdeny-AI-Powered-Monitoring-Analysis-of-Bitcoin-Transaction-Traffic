"""Module 8: Alert Management Service."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.database import Database

from app.database import COLLECTION_ALERTS


def list_alerts(
    db: Database,
    status_filter: Optional[str] = None,
    risk_level: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    """Retrieve paginated alerts with optional filters."""
    query: Dict[str, Any] = {}
    if status_filter and status_filter != "All":
        query["status"] = status_filter
    if risk_level and risk_level != "All":
        query["risk_level"] = risk_level
    if search:
        term = search.strip()
        query["$or"] = [
            {"alert_id": {"$regex": term, "$options": "i"}},
            {"txid": {"$regex": term, "$options": "i"}},
        ]

    total = db[COLLECTION_ALERTS].count_documents(query)
    skip = (page - 1) * page_size
    items = list(
        db[COLLECTION_ALERTS]
        .find(query, {"_id": 0})
        .sort("created_at", DESCENDING)
        .skip(skip)
        .limit(page_size)
    )
    total_pages = max(1, (total + page_size - 1) // page_size)
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


def get_alert_by_id(db: Database, alert_id: str) -> Dict[str, Any]:
    """Fetch single alert by alert_id."""
    alert = db[COLLECTION_ALERTS].find_one({"alert_id": alert_id}, {"_id": 0})
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert '{alert_id}' was not found.",
        )
    return alert


def update_alert_status(
    db: Database,
    alert_id: str,
    new_status: str,
    actor_username: str,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Acknowledge or resolve an alert and record who updated it."""
    existing = db[COLLECTION_ALERTS].find_one({"alert_id": alert_id})
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert '{alert_id}' was not found.",
        )

    updates: Dict[str, Any] = {
        "status": new_status,
        "updated_at": datetime.now(timezone.utc),
    }
    if notes is not None:
        updates["notes"] = notes
    if new_status == "Acknowledged":
        updates["acknowledged_by"] = actor_username
    elif new_status == "Resolved":
        updates["resolved_by"] = actor_username
        if not existing.get("acknowledged_by"):
            updates["acknowledged_by"] = actor_username

    db[COLLECTION_ALERTS].update_one({"alert_id": alert_id}, {"$set": updates})
    return db[COLLECTION_ALERTS].find_one({"alert_id": alert_id}, {"_id": 0})
