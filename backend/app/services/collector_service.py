"""Module 2 & 3: Transaction Collection, Enrichment, Deduplication, and Storage."""

from typing import Any, Dict, List, Optional
import uuid

from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.database import (
    COLLECTION_ALERTS,
    COLLECTION_COLLECTION_LOGS,
    COLLECTION_TRANSACTIONS,
)
from app.ml.detector import anomaly_detector
from app.ml.preprocessor import extract_transaction_features
from app.models.collections import (
    build_alert_doc,
    build_collection_log_doc,
    build_transaction_doc,
)
from app.services.mempool_service import (
    MempoolAPIError,
    mempool_service,
    normalize_mempool_tx_payload,
)
from app.services.risk_service import calculate_risk_score, risk_config
from app.utils.logger import get_logger

logger = get_logger("bitguard.collector")


def _offline_demo_samples() -> List[Dict[str, Any]]:
    """
    Explicitly labelled offline demo samples ONLY used if
    ALLOW_OFFLINE_DEMO_FALLBACK is turned on and Mempool.space is unreachable.
    """
    return [
        {
            "txid": "d" * 63 + "1",
            "amount_satoshis": 185_000_000,
            "fee_satoshis": 4200,
            "vsize": 225,
            "input_count": 2,
            "output_count": 2,
            "confirmed": False,
        },
        {
            "txid": "d" * 63 + "2",
            "amount_satoshis": 4_200_000_000,
            "fee_satoshis": 350_000,
            "vsize": 1400,
            "input_count": 28,
            "output_count": 2,
            "confirmed": False,
        },
    ]


def analyze_and_store_transaction(
    db: Database,
    normalized_tx: Dict[str, Any],
    source: str = "mempool.space",
    is_demo: bool = False,
) -> tuple[Dict[str, Any], bool, bool]:
    """
    Extract features, run AI anomaly prediction + risk scoring, store in MongoDB,
    and generate an alert if thresholds are met (preventing duplicate alerts).

    Returns: (transaction_doc, was_inserted, alert_created)
    """
    txid = normalized_tx["txid"]
    existing = db[COLLECTION_TRANSACTIONS].find_one({"txid": txid}, {"_id": 0})
    if existing is not None:
        return existing, False, False

    features = extract_transaction_features(normalized_tx)
    ai_result = anomaly_detector.predict(features)
    risk_result = calculate_risk_score(features, ai_result, risk_config)

    tx_doc = build_transaction_doc(
        tx_raw=normalized_tx,
        features=features,
        prediction=ai_result["prediction"],
        anomaly_score=ai_result["anomaly_score"],
        risk_score=risk_result["risk_score"],
        risk_level=risk_result["risk_level"],
        reasons=risk_result["reasons"],
        source=source,
        is_demo=is_demo,
    )

    was_inserted = False
    try:
        db[COLLECTION_TRANSACTIONS].insert_one(dict(tx_doc))
        was_inserted = True
    except DuplicateKeyError:
        existing = db[COLLECTION_TRANSACTIONS].find_one({"txid": txid}, {"_id": 0})
        if existing is not None:
            return existing, False, False

    alert_created = False
    should_alert = (
        risk_result["risk_score"] >= risk_config.alert_risk_threshold
        or ai_result["prediction"] == "Anomaly"
        or risk_result["risk_level"] == "High"
    )
    if should_alert and not is_demo:
        alert_id = f"ALT-{uuid.uuid4().hex[:10].upper()}"
        reason_text = " ".join(risk_result["reasons"])
        alert_doc = build_alert_doc(
            alert_id=alert_id,
            txid=txid,
            risk_score=risk_result["risk_score"],
            risk_level=risk_result["risk_level"],
            prediction=ai_result["prediction"],
            reason=reason_text,
            amount_btc=features["amount_btc"],
        )
        try:
            db[COLLECTION_ALERTS].insert_one(alert_doc)
            alert_created = True
        except DuplicateKeyError:
            alert_created = False

    return tx_doc, was_inserted, alert_created


def collect_live_transactions(db: Database, limit: int = 10) -> Dict[str, Any]:
    """
    Fetch recent mempool transactions from Mempool.space, enrich top items with
    /tx/{txid} for full input/output counts, score, and persist to MongoDB.
    """
    mempool_stats: Dict[str, Any] = {}
    stored_txs: List[Dict[str, Any]] = []
    inserted_count = 0
    duplicate_count = 0
    alerts_created = 0

    try:
        recent_list = mempool_service.get_recent_mempool_transactions()[:limit]
        try:
            mempool_stats = mempool_service.get_mempool_stats()
        except MempoolAPIError:
            mempool_stats = {}

        for item in recent_list:
            txid = item.get("txid")
            if not txid:
                continue
            # Check if already stored to avoid redundant /tx/{txid} API calls
            existing = db[COLLECTION_TRANSACTIONS].find_one({"txid": txid}, {"_id": 0})
            if existing is not None:
                duplicate_count += 1
                stored_txs.append(existing)
                continue

            # Enrich with full /tx/{txid} for accurate input/output counts when available
            try:
                full_tx = mempool_service.get_transaction_details(txid)
                normalized = normalize_mempool_tx_payload(full_tx)
            except MempoolAPIError:
                normalized = normalize_mempool_tx_payload(item)

            doc, inserted, alerted = analyze_and_store_transaction(
                db, normalized, source="mempool.space", is_demo=False
            )
            if inserted:
                inserted_count += 1
            else:
                duplicate_count += 1
            if alerted:
                alerts_created += 1
            stored_txs.append(doc)

        log_doc = build_collection_log_doc(
            status="success",
            fetched_count=len(recent_list),
            inserted_count=inserted_count,
            duplicate_count=duplicate_count,
            alerts_created=alerts_created,
            source="mempool.space",
        )
        db[COLLECTION_COLLECTION_LOGS].insert_one(log_doc)

        return {
            "status": "success",
            "source": "mempool.space",
            "is_demo": False,
            "fetched_count": len(recent_list),
            "inserted_count": inserted_count,
            "duplicate_count": duplicate_count,
            "alerts_created": alerts_created,
            "mempool_stats": mempool_stats,
            "transactions": stored_txs,
            "message": "Collected live public mempool transactions from Mempool.space.",
        }

    except MempoolAPIError as exc:
        logger.warning("Live collection error: %s", exc)
        db[COLLECTION_COLLECTION_LOGS].insert_one(
            build_collection_log_doc(
                status="error",
                fetched_count=0,
                inserted_count=0,
                duplicate_count=0,
                alerts_created=0,
                source="mempool.space",
                error_message=str(exc),
            )
        )
        if risk_config.allow_offline_demo_fallback:
            demo_txs = []
            for sample in _offline_demo_samples():
                doc, inserted, _ = analyze_and_store_transaction(
                    db, sample, source="offline_demo_sample", is_demo=True
                )
                if inserted:
                    inserted_count += 1
                demo_txs.append(doc)
            return {
                "status": "offline_demo",
                "source": "offline_demo_sample",
                "is_demo": True,
                "fetched_count": len(demo_txs),
                "inserted_count": inserted_count,
                "duplicate_count": 0,
                "alerts_created": 0,
                "mempool_stats": {},
                "transactions": demo_txs,
                "message": (
                    f"OFFLINE DEMO MODE: Mempool.space unavailable ({exc}). "
                    "Showing clearly labelled offline demo samples, not live blockchain data."
                ),
            }
        raise


def fetch_and_store_single_tx(db: Database, txid: str) -> Optional[Dict[str, Any]]:
    """Look up a single transaction in MongoDB first, then Mempool.space."""
    existing = db[COLLECTION_TRANSACTIONS].find_one({"txid": txid}, {"_id": 0})
    if existing is not None:
        return existing

    full_tx = mempool_service.get_transaction_details(txid)
    normalized = normalize_mempool_tx_payload(full_tx)
    doc, _, _ = analyze_and_store_transaction(db, normalized, source="mempool.space", is_demo=False)
    return doc
