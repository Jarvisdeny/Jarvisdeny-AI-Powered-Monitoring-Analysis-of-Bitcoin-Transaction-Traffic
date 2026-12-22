"""Module 7: Public Bitcoin Wallet Address Analysis Service."""

from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import HTTPException, status
from pymongo.database import Database

from app.database import COLLECTION_WALLET_ANALYSES
from app.ml.preprocessor import SATOSHIS_PER_BTC
from app.services.mempool_service import mempool_service, normalize_mempool_tx_payload
from app.utils.btc_validators import validate_bitcoin_address


def analyze_wallet_address(db: Database, address: str) -> Dict[str, Any]:
    """
    Validate a public Bitcoin address, retrieve public chain & mempool stats
    from Mempool.space, compute explainable risk indicators, and store history.

    Never requests private keys or claims real-world owner attribution.
    """
    clean_addr = address.strip()
    is_valid, addr_type_or_err = validate_bitcoin_address(clean_addr)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=addr_type_or_err,
        )

    addr_info = mempool_service.get_address_info(clean_addr)
    raw_txs = mempool_service.get_address_transactions(clean_addr)

    chain = addr_info.get("chain_stats") or {}
    mempool = addr_info.get("mempool_stats") or {}

    funded_chain = int(chain.get("funded_txo_sum", 0) or 0)
    spent_chain = int(chain.get("spent_txo_sum", 0) or 0)
    confirmed_balance_sat = funded_chain - spent_chain

    funded_mempool = int(mempool.get("funded_txo_sum", 0) or 0)
    spent_mempool = int(mempool.get("spent_txo_sum", 0) or 0)
    unconfirmed_balance_sat = funded_mempool - spent_mempool

    confirmed_tx_count = int(chain.get("tx_count", 0) or 0)
    unconfirmed_tx_count = int(mempool.get("tx_count", 0) or 0)

    recent_txs: List[Dict[str, Any]] = []
    high_fee_txs = 0
    large_io_txs = 0

    for raw_tx in raw_txs[:20]:
        norm = normalize_mempool_tx_payload(raw_tx)
        fee_rate = round(norm["fee_satoshis"] / max(1, norm["vsize"]), 2)
        if fee_rate >= 100.0:
            high_fee_txs += 1
        if norm["input_count"] >= 15 or norm["output_count"] >= 15:
            large_io_txs += 1
        recent_txs.append(
            {
                "txid": norm["txid"],
                "amount_btc": round(norm["amount_satoshis"] / SATOSHIS_PER_BTC, 8),
                "fee_satoshis": norm["fee_satoshis"],
                "fee_rate_sat_vb": fee_rate,
                "input_count": norm["input_count"],
                "output_count": norm["output_count"],
                "confirmed": norm["confirmed"],
                "block_height": norm["block_height"],
                "timestamp": (
                    norm["tx_timestamp"].isoformat() if norm.get("tx_timestamp") else None
                ),
            }
        )

    # Explainable wallet risk indicators
    indicators: List[Dict[str, str]] = []
    risk_score = 10

    if unconfirmed_tx_count >= 5:
        risk_score += 20
        indicators.append(
            {
                "indicator": "Elevated Unconfirmed Activity",
                "severity": "Medium",
                "detail": f"{unconfirmed_tx_count} unconfirmed transactions currently pending in mempool.",
            }
        )
    if confirmed_tx_count >= 1000:
        risk_score += 18
        indicators.append(
            {
                "indicator": "High Historical Transaction Volume",
                "severity": "Medium",
                "detail": f"Address has participated in {confirmed_tx_count} confirmed transactions (typical of exchanges, services, or automated wallets).",
            }
        )
    if high_fee_txs > 0:
        risk_score += min(20, high_fee_txs * 8)
        indicators.append(
            {
                "indicator": "High-Priority Fee Patterns",
                "severity": "Medium",
                "detail": f"{high_fee_txs} recent transaction(s) used fee rates >= 100 sat/vB.",
            }
        )
    if large_io_txs > 0:
        risk_score += min(22, large_io_txs * 10)
        indicators.append(
            {
                "indicator": "Multi-Input / Multi-Output Structuring",
                "severity": "High" if large_io_txs >= 3 else "Medium",
                "detail": f"{large_io_txs} recent transaction(s) involved >= 15 inputs or outputs.",
            }
        )

    total_received_btc = round(funded_chain / SATOSHIS_PER_BTC, 8)
    total_spent_btc = round(spent_chain / SATOSHIS_PER_BTC, 8)
    confirmed_balance_btc = round(confirmed_balance_sat / SATOSHIS_PER_BTC, 8)
    unconfirmed_balance_btc = round(unconfirmed_balance_sat / SATOSHIS_PER_BTC, 8)

    if confirmed_balance_btc >= 50 and confirmed_tx_count > 0 and total_spent_btc / max(total_received_btc, 1e-8) < 0.05:
        indicators.append(
            {
                "indicator": "Accumulation Pattern",
                "severity": "Low",
                "detail": "Address retains over 95% of received funds with minimal outgoing transfers.",
            }
        )

    if not indicators:
        indicators.append(
            {
                "indicator": "Normal Public Activity Profile",
                "severity": "Low",
                "detail": "No unusual mempool bursts, extreme fees, or dense fan-in/fan-out patterns observed in recent transactions.",
            }
        )

    risk_score = min(100, risk_score)
    risk_level = "Low" if risk_score <= 34 else ("Medium" if risk_score <= 69 else "High")
    now = datetime.now(timezone.utc)

    result = {
        "address": clean_addr,
        "address_type": addr_type_or_err,
        "confirmed_tx_count": confirmed_tx_count,
        "unconfirmed_tx_count": unconfirmed_tx_count,
        "total_received_satoshis": funded_chain,
        "total_received_btc": total_received_btc,
        "total_spent_satoshis": spent_chain,
        "total_spent_btc": total_spent_btc,
        "confirmed_balance_satoshis": confirmed_balance_sat,
        "confirmed_balance_btc": confirmed_balance_btc,
        "unconfirmed_balance_satoshis": unconfirmed_balance_sat,
        "unconfirmed_balance_btc": unconfirmed_balance_btc,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "risk_indicators": indicators,
        "recent_transactions": recent_txs,
        "disclaimer": (
            "Educational public-ledger analysis only. BitGuard AI does not identify real-world wallet owners "
            "and does not classify public addresses as fraudulent or criminal."
        ),
        "source": "mempool.space",
        "is_demo": False,
        "analyzed_at": now,
    }

    db[COLLECTION_WALLET_ANALYSES].insert_one(dict(result))
    return result


def get_wallet_transactions(address: str) -> List[Dict[str, Any]]:
    """Validate address and fetch raw recent transactions from Mempool.space."""
    clean_addr = address.strip()
    is_valid, err_msg = validate_bitcoin_address(clean_addr)
    if not is_valid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)

    raw_txs = mempool_service.get_address_transactions(clean_addr)
    formatted = []
    for raw_tx in raw_txs[:25]:
        norm = normalize_mempool_tx_payload(raw_tx)
        formatted.append(
            {
                "txid": norm["txid"],
                "amount_satoshis": norm["amount_satoshis"],
                "amount_btc": round(norm["amount_satoshis"] / SATOSHIS_PER_BTC, 8),
                "fee_satoshis": norm["fee_satoshis"],
                "fee_rate_sat_vb": round(norm["fee_satoshis"] / max(1, norm["vsize"]), 2),
                "vsize": norm["vsize"],
                "input_count": norm["input_count"],
                "output_count": norm["output_count"],
                "confirmed": norm["confirmed"],
                "block_height": norm["block_height"],
                "tx_timestamp": norm["tx_timestamp"],
            }
        )
    return formatted
