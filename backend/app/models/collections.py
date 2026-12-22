"""Database document builders for consistent MongoDB schemas."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def utc_now() -> datetime:
    """Return timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def build_user_doc(
    username: str,
    email: str,
    password_hash: str,
    full_name: str,
    role: str = "admin",
) -> Dict[str, Any]:
    """Build a user document without plain-text passwords."""
    now = utc_now()
    return {
        "username": username.strip(),
        "email": email.strip().lower(),
        "full_name": full_name.strip(),
        "password_hash": password_hash,
        "role": role,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }


def build_transaction_doc(
    tx_raw: Dict[str, Any],
    features: Dict[str, Any],
    prediction: str,
    anomaly_score: float,
    risk_score: int,
    risk_level: str,
    reasons: List[str],
    source: str = "mempool.space",
    is_demo: bool = False,
) -> Dict[str, Any]:
    """Build a canonical transaction record using integer satoshis as source of truth."""
    now = utc_now()
    return {
        "txid": tx_raw["txid"],
        "amount_satoshis": int(features["amount_satoshis"]),
        "amount_btc": float(features["amount_btc"]),
        "fee_satoshis": int(features["fee_satoshis"]),
        "fee_rate_sat_vb": float(features["fee_rate_sat_vb"]),
        "vsize": int(features["vsize"]),
        "weight": tx_raw.get("weight"),
        "input_count": int(features["input_count"]),
        "output_count": int(features["output_count"]),
        "confirmed": bool(tx_raw.get("confirmed", False)),
        "block_height": tx_raw.get("block_height"),
        "block_time": tx_raw.get("block_time"),
        "tx_timestamp": tx_raw.get("tx_timestamp") or now,
        "status": "Confirmed" if tx_raw.get("confirmed") else "Unconfirmed (Mempool)",
        "prediction": prediction,
        "anomaly_score": float(anomaly_score),
        "risk_score": int(risk_score),
        "risk_level": risk_level,
        "risk_reasons": reasons,
        "inputs_summary": tx_raw.get("inputs_summary", []),
        "outputs_summary": tx_raw.get("outputs_summary", []),
        "source": source,
        "is_demo": is_demo,
        "collected_at": now,
    }


def build_alert_doc(
    alert_id: str,
    txid: str,
    risk_score: int,
    risk_level: str,
    prediction: str,
    reason: str,
    amount_btc: float,
) -> Dict[str, Any]:
    """Build an alert document for anomalous or elevated-risk transactions."""
    now = utc_now()
    return {
        "alert_id": alert_id,
        "txid": txid,
        "risk_score": int(risk_score),
        "risk_level": risk_level,
        "prediction": prediction,
        "reason": reason,
        "amount_btc": float(amount_btc),
        "status": "Open",
        "acknowledged_by": None,
        "resolved_by": None,
        "notes": None,
        "created_at": now,
        "updated_at": now,
    }


def build_collection_log_doc(
    status: str,
    fetched_count: int,
    inserted_count: int,
    duplicate_count: int,
    alerts_created: int,
    source: str,
    error_message: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a collection run audit log document."""
    return {
        "status": status,
        "fetched_count": fetched_count,
        "inserted_count": inserted_count,
        "duplicate_count": duplicate_count,
        "alerts_created": alerts_created,
        "source": source,
        "error_message": error_message,
        "timestamp": utc_now(),
    }
