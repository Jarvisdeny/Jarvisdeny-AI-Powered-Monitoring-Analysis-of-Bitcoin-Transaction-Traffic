"""Module 9: Analytics Dashboard Aggregation Service."""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List

from pymongo import DESCENDING
from pymongo.database import Database

from app.database import (
    COLLECTION_ALERTS,
    COLLECTION_COLLECTION_LOGS,
    COLLECTION_TRANSACTIONS,
)
from app.services.mempool_service import mempool_service


def get_analytics_summary(db: Database) -> Dict[str, Any]:
    """Compute live dashboard KPI metrics directly from MongoDB collections."""
    tx_col = db[COLLECTION_TRANSACTIONS]
    alert_col = db[COLLECTION_ALERTS]

    total_transactions = tx_col.count_documents({})
    normal_transactions = tx_col.count_documents({"prediction": "Normal"})
    anomalous_transactions = tx_col.count_documents({"prediction": "Anomaly"})

    low_risk = tx_col.count_documents({"risk_level": "Low"})
    medium_risk = tx_col.count_documents({"risk_level": "Medium"})
    high_risk = tx_col.count_documents({"risk_level": "High"})

    total_alerts = alert_col.count_documents({})
    open_alerts = alert_col.count_documents({"status": "Open"})

    # Sum total BTC volume using integer satoshis for accuracy
    pipeline = [
        {
            "$group": {
                "_id": None,
                "total_satoshis": {"$sum": "$amount_satoshis"},
                "avg_fee_rate": {"$avg": "$fee_rate_sat_vb"},
                "avg_risk_score": {"$avg": "$risk_score"},
            }
        }
    ]
    agg_res = list(tx_col.aggregate(pipeline))
    if agg_res:
        total_btc_volume = round(agg_res[0]["total_satoshis"] / 100_000_000, 8)
        avg_fee_rate = round(float(agg_res[0]["avg_fee_rate"] or 0.0), 2)
        avg_risk_score = round(float(agg_res[0]["avg_risk_score"] or 0.0), 2)
    else:
        total_btc_volume = 0.0
        avg_fee_rate = 0.0
        avg_risk_score = 0.0

    last_log = db[COLLECTION_COLLECTION_LOGS].find_one(
        {}, {"_id": 0}, sort=[("timestamp", DESCENDING)]
    )
    last_collection_time = last_log["timestamp"] if last_log else None

    recent_transactions = list(
        tx_col.find({}, {"_id": 0}).sort("collected_at", DESCENDING).limit(8)
    )
    recent_alerts = list(
        alert_col.find({}, {"_id": 0}).sort("created_at", DESCENDING).limit(5)
    )

    return {
        "total_transactions": total_transactions,
        "normal_transactions": normal_transactions,
        "anomalous_transactions": anomalous_transactions,
        "low_risk_transactions": low_risk,
        "medium_risk_transactions": medium_risk,
        "high_risk_transactions": high_risk,
        "total_alerts": total_alerts,
        "open_alerts": open_alerts,
        "total_btc_volume": total_btc_volume,
        "avg_fee_rate": avg_fee_rate,
        "avg_risk_score": avg_risk_score,
        "api_status": mempool_service.last_status,
        "last_collection_time": last_collection_time,
        "recent_transactions": recent_transactions,
        "recent_alerts": recent_alerts,
    }


def get_activity_timeline(db: Database, limit_buckets: int = 24) -> List[Dict[str, Any]]:
    """Group stored transactions into chronological buckets for activity charts."""
    docs = list(
        db[COLLECTION_TRANSACTIONS]
        .find({}, {"_id": 0, "collected_at": 1, "prediction": 1, "amount_satoshis": 1, "risk_score": 1})
        .sort("collected_at", DESCENDING)
        .limit(500)
    )
    if not docs:
        return []

    buckets: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"timestamp": "", "total": 0, "normal": 0, "anomaly": 0, "volume_btc": 0.0}
    )

    for doc in reversed(docs):
        ts = doc.get("collected_at")
        if isinstance(ts, str):
            ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if not isinstance(ts, datetime):
            ts = datetime.now(timezone.utc)
        bucket_key = ts.strftime("%m-%d %H:%M")
        entry = buckets[bucket_key]
        entry["timestamp"] = bucket_key
        entry["total"] += 1
        if doc.get("prediction") == "Anomaly":
            entry["anomaly"] += 1
        else:
            entry["normal"] += 1
        entry["volume_btc"] = round(
            entry["volume_btc"] + (int(doc.get("amount_satoshis", 0)) / 100_000_000), 4
        )

    series = list(buckets.values())
    return series[-limit_buckets:]


def get_risk_distribution(db: Database) -> Dict[str, Any]:
    """Return risk-level and prediction distribution breakdown."""
    tx_col = db[COLLECTION_TRANSACTIONS]
    low = tx_col.count_documents({"risk_level": "Low"})
    medium = tx_col.count_documents({"risk_level": "Medium"})
    high = tx_col.count_documents({"risk_level": "High"})
    normal = tx_col.count_documents({"prediction": "Normal"})
    anomaly = tx_col.count_documents({"prediction": "Anomaly"})

    return {
        "risk_levels": [
            {"label": "Low", "count": low},
            {"label": "Medium", "count": medium},
            {"label": "High", "count": high},
        ],
        "predictions": [
            {"label": "Normal", "count": normal},
            {"label": "Anomaly", "count": anomaly},
        ],
    }
