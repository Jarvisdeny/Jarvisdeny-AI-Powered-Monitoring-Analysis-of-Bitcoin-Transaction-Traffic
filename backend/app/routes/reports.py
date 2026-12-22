"""Module 10: CSV and PDF Report Download API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pymongo.database import Database

from app.dependencies import get_current_user, get_db
from app.services.report_service import (
    generate_alerts_pdf,
    generate_transactions_csv,
    generate_transactions_pdf,
)

router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"],
    dependencies=[Depends(get_current_user)],
)


def _validate_dates(start_date: Optional[str], end_date: Optional[str]) -> None:
    from datetime import datetime

    for label, val in [("start_date", start_date), ("end_date", end_date)]:
        if val:
            try:
                datetime.fromisoformat(val)
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid {label} format. Use YYYY-MM-DD.",
                ) from exc


@router.get("/transactions/csv")
def download_transactions_csv(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    db: Database = Depends(get_db),
) -> Response:
    """Download filtered transaction history as CSV."""
    _validate_dates(start_date, end_date)
    csv_text = generate_transactions_csv(
        db=db, start_date=start_date, end_date=end_date, risk_level=risk_level
    )
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=bitguard_transactions_report.csv"},
    )


@router.get("/transactions/pdf")
def download_transactions_pdf(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    db: Database = Depends(get_db),
) -> Response:
    """Download filtered transaction & risk analysis report as PDF."""
    _validate_dates(start_date, end_date)
    pdf_bytes = generate_transactions_pdf(
        db=db, start_date=start_date, end_date=end_date, risk_level=risk_level
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=bitguard_transactions_report.pdf"},
    )


@router.get("/alerts/pdf")
def download_alerts_pdf(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Database = Depends(get_db),
) -> Response:
    """Download filtered alerts report as PDF."""
    _validate_dates(start_date, end_date)
    pdf_bytes = generate_alerts_pdf(
        db=db, start_date=start_date, end_date=end_date, status_filter=status_filter
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=bitguard_alerts_report.pdf"},
    )
