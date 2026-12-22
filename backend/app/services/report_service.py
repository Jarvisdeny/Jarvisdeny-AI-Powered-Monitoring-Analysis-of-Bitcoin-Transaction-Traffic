"""Module 10: CSV and PDF Report Generation Service."""

import csv
from datetime import datetime, timezone
import io
from typing import Any, Dict, List, Optional

from pymongo import DESCENDING
from pymongo.database import Database
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.database import COLLECTION_ALERTS, COLLECTION_TRANSACTIONS


def _build_date_query(
    field_name: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> Dict[str, Any]:
    """Build inclusive MongoDB date range filter from ISO date strings (YYYY-MM-DD)."""
    date_filter: Dict[str, Any] = {}
    if start_date:
        dt = datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc)
        date_filter["$gte"] = dt
    if end_date:
        dt = datetime.fromisoformat(end_date).replace(
            hour=23, minute=59, second=59, microsecond=999999, tzinfo=timezone.utc
        )
        date_filter["$lte"] = dt
    return {field_name: date_filter} if date_filter else {}


def generate_transactions_csv(
    db: Database,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    risk_level: Optional[str] = None,
) -> str:
    """Generate a CSV report of filtered transaction history and risk analysis."""
    query = _build_date_query("collected_at", start_date, end_date)
    if risk_level and risk_level != "All":
        query["risk_level"] = risk_level

    rows = list(
        db[COLLECTION_TRANSACTIONS]
        .find(query, {"_id": 0})
        .sort("collected_at", DESCENDING)
        .limit(2000)
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["BitGuard AI - Bitcoin Transaction & Risk Analysis Report"])
    writer.writerow([f"Generated UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"])
    writer.writerow([f"Filters: start_date={start_date or 'All'}, end_date={end_date or 'All'}, risk_level={risk_level or 'All'}"])
    writer.writerow(["Note: Educational anomaly-monitoring report. Statistical anomalies do not constitute proof of fraud."])
    writer.writerow([])
    writer.writerow([
        "TXID",
        "Amount (BTC)",
        "Amount (Satoshis)",
        "Fee (Satoshis)",
        "Fee Rate (sat/vB)",
        "vSize",
        "Inputs",
        "Outputs",
        "Status",
        "AI Prediction",
        "Anomaly Score",
        "Risk Score",
        "Risk Level",
        "Collected At (UTC)",
    ])

    for tx in rows:
        collected = tx.get("collected_at")
        collected_str = collected.isoformat() if isinstance(collected, datetime) else str(collected or "")
        writer.writerow([
            tx.get("txid", ""),
            tx.get("amount_btc", 0),
            tx.get("amount_satoshis", 0),
            tx.get("fee_satoshis", 0),
            tx.get("fee_rate_sat_vb", 0),
            tx.get("vsize", 0),
            tx.get("input_count", 0),
            tx.get("output_count", 0),
            tx.get("status", ""),
            tx.get("prediction", ""),
            tx.get("anomaly_score", 0),
            tx.get("risk_score", 0),
            tx.get("risk_level", ""),
            collected_str,
        ])

    return output.getvalue()


def generate_transactions_pdf(
    db: Database,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    risk_level: Optional[str] = None,
) -> bytes:
    """Generate a formatted PDF report of transaction history and summary metrics."""
    query = _build_date_query("collected_at", start_date, end_date)
    if risk_level and risk_level != "All":
        query["risk_level"] = risk_level

    rows = list(
        db[COLLECTION_TRANSACTIONS]
        .find(query, {"_id": 0})
        .sort("collected_at", DESCENDING)
        .limit(150)
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), topMargin=32, bottomMargin=32)
    styles = getSampleStyleSheet()
    elements: List[Any] = []

    elements.append(Paragraph("<b>BitGuard AI - Transaction & Risk Analysis Report</b>", styles["Title"]))
    elements.append(
        Paragraph(
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} | "
            f"Date Range: {start_date or 'All'} to {end_date or 'All'} | "
            f"Risk Filter: {risk_level or 'All'}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 8))
    elements.append(
        Paragraph(
            "<i>Disclaimer: BitGuard AI is an educational anomaly-monitoring platform. "
            "Statistical anomalies and risk scores do not prove criminal or fraudulent activity.</i>",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 12))

    total = len(rows)
    anomalies = sum(1 for r in rows if r.get("prediction") == "Anomaly")
    high_risk = sum(1 for r in rows if r.get("risk_level") == "High")
    total_btc = sum(int(r.get("amount_satoshis", 0)) for r in rows) / 100_000_000

    summary_data = [
        ["Transactions Included", "Anomalies Detected", "High-Risk Count", "Total Volume (BTC)"],
        [str(total), str(anomalies), str(high_risk), f"{total_btc:.6f} BTC"],
    ]
    summary_table = Table(summary_data, colWidths=[165, 165, 165, 165])
    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0E1625")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F1F5F9")),
        ])
    )
    elements.append(summary_table)
    elements.append(Spacer(1, 16))

    table_data = [["TXID (Short)", "Amount (BTC)", "Fee (sat/vB)", "I/O", "Prediction", "Risk Score", "Risk Level"]]
    for tx in rows[:80]:
        txid = tx.get("txid", "")
        short_txid = f"{txid[:14]}...{txid[-8:]}" if len(txid) > 24 else txid
        table_data.append([
            short_txid,
            f"{float(tx.get('amount_btc', 0)):.6f}",
            f"{float(tx.get('fee_rate_sat_vb', 0)):.1f}",
            f"{tx.get('input_count', 0)}/{tx.get('output_count', 0)}",
            str(tx.get("prediction", "")),
            str(tx.get("risk_score", 0)),
            str(tx.get("risk_level", "")),
        ])

    if len(table_data) == 1:
        table_data.append(["No records match filters", "-", "-", "-", "-", "-", "-"])

    tx_table = Table(table_data, colWidths=[175, 100, 90, 60, 85, 75, 75])
    tx_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111C2D")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ])
    )
    elements.append(tx_table)
    doc.build(elements)
    return buffer.getvalue()


def generate_alerts_pdf(
    db: Database,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    status_filter: Optional[str] = None,
) -> bytes:
    """Generate a formatted PDF report of generated alerts and their triage statuses."""
    query = _build_date_query("created_at", start_date, end_date)
    if status_filter and status_filter != "All":
        query["status"] = status_filter

    alerts = list(
        db[COLLECTION_ALERTS].find(query, {"_id": 0}).sort("created_at", DESCENDING).limit(150)
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), topMargin=32, bottomMargin=32)
    styles = getSampleStyleSheet()
    elements: List[Any] = []

    elements.append(Paragraph("<b>BitGuard AI - Security & Anomaly Alert Report</b>", styles["Title"]))
    elements.append(
        Paragraph(
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} | "
            f"Status Filter: {status_filter or 'All'} | Total Alerts: {len(alerts)}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 12))

    table_data = [["Alert ID", "TXID (Short)", "Amount (BTC)", "Risk Score", "Level", "Status", "Detection Reason"]]
    for item in alerts[:80]:
        txid = item.get("txid", "")
        short_tx = f"{txid[:12]}...{txid[-6:]}" if len(txid) > 20 else txid
        reason = str(item.get("reason", ""))[:72]
        table_data.append([
            str(item.get("alert_id", "")),
            short_tx,
            f"{float(item.get('amount_btc', 0)):.5f}",
            str(item.get("risk_score", 0)),
            str(item.get("risk_level", "")),
            str(item.get("status", "")),
            reason,
        ])

    if len(table_data) == 1:
        table_data.append(["No alerts match filters", "-", "-", "-", "-", "-", "-"])

    alert_table = Table(table_data, colWidths=[95, 130, 80, 65, 60, 80, 210])
    alert_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111C2D")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ])
    )
    elements.append(alert_table)
    doc.build(elements)
    return buffer.getvalue()
