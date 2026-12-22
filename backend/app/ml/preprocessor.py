"""Module 4: Data Preprocessing and Feature Engineering for Bitcoin transactions."""

from typing import Any, Dict, List, Optional, Tuple
import math

import numpy as np
import pandas as pd

SATOSHIS_PER_BTC = 100_000_000

MODEL_FEATURE_COLUMNS: List[str] = [
    "amount_btc",
    "fee_satoshis",
    "fee_rate_sat_vb",
    "vsize",
    "input_count",
    "output_count",
    "io_ratio",
    "tx_age_seconds",
    "address_tx_count",
]


def _to_optional_float(value: Any) -> Optional[float]:
    """Convert numeric value to float or None if missing/NaN."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("Boolean is not a valid numeric feature value.")
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric value: {value!r}") from exc
    if math.isnan(parsed) or math.isinf(parsed):
        return None
    return parsed


def _to_required_int(value: Any, name: str, min_value: int = 0) -> int:
    """Validate and convert required integer feature."""
    if value is None or isinstance(value, bool):
        raise ValueError(f"Missing or invalid required field '{name}'.")
    try:
        parsed = int(round(float(value)))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Field '{name}' must be an integer, got {value!r}.") from exc
    if parsed < min_value:
        raise ValueError(f"Field '{name}' must be >= {min_value}, got {parsed}.")
    return parsed


def extract_transaction_features(raw_tx: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract and validate numerical features from a raw Bitcoin transaction dictionary.

    Important: Missing optional blockchain metadata (such as tx_age_seconds or
    address_tx_count) is preserved as None rather than assumed to be zero.
    """
    if not isinstance(raw_tx, dict):
        raise ValueError("Transaction payload must be a dictionary.")

    # Source of truth: integer satoshis when provided
    raw_satoshis = raw_tx.get("amount_satoshis")
    raw_btc = raw_tx.get("amount_btc")
    if raw_satoshis is not None:
        amount_satoshis = _to_required_int(raw_satoshis, "amount_satoshis", min_value=0)
        amount_btc = round(amount_satoshis / SATOSHIS_PER_BTC, 8)
    elif raw_btc is not None:
        btc_val = _to_optional_float(raw_btc)
        if btc_val is None or btc_val < 0:
            raise ValueError("Field 'amount_btc' must be a non-negative number.")
        amount_satoshis = int(round(btc_val * SATOSHIS_PER_BTC))
        amount_btc = round(amount_satoshis / SATOSHIS_PER_BTC, 8)
    else:
        raise ValueError("Either 'amount_satoshis' or 'amount_btc' must be provided.")

    fee_satoshis = _to_required_int(raw_tx.get("fee_satoshis"), "fee_satoshis", min_value=0)
    vsize = _to_required_int(raw_tx.get("vsize"), "vsize", min_value=1)
    input_count = _to_required_int(raw_tx.get("input_count"), "input_count", min_value=1)
    output_count = _to_required_int(raw_tx.get("output_count"), "output_count", min_value=1)

    fee_rate_sat_vb = round(fee_satoshis / vsize, 4)
    io_ratio = round(input_count / output_count, 4)

    tx_age_seconds = _to_optional_float(raw_tx.get("tx_age_seconds"))
    if tx_age_seconds is not None and tx_age_seconds < 0:
        raise ValueError("Field 'tx_age_seconds' cannot be negative.")

    address_tx_count_raw = _to_optional_float(raw_tx.get("address_tx_count"))
    if address_tx_count_raw is not None and address_tx_count_raw < 0:
        raise ValueError("Field 'address_tx_count' cannot be negative.")
    address_tx_count = int(round(address_tx_count_raw)) if address_tx_count_raw is not None else None

    return {
        "amount_satoshis": amount_satoshis,
        "amount_btc": amount_btc,
        "fee_satoshis": fee_satoshis,
        "fee_rate_sat_vb": fee_rate_sat_vb,
        "vsize": vsize,
        "input_count": input_count,
        "output_count": output_count,
        "io_ratio": io_ratio,
        "tx_age_seconds": tx_age_seconds,
        "address_tx_count": address_tx_count,
    }


def preprocess_records(
    records: List[Dict[str, Any]],
    deduplicate_by_txid: bool = True,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]], List[str]]:
    """
    Clean, deduplicate, and convert raw transaction dicts into a feature DataFrame.

    Returns:
        (features_df, valid_extracted_list, skipped_errors)
    """
    seen_txids: set[str] = set()
    extracted_rows: List[Dict[str, Any]] = []
    skipped_errors: List[str] = []

    for idx, item in enumerate(records):
        txid = item.get("txid") if isinstance(item, dict) else None
        if deduplicate_by_txid and isinstance(txid, str) and txid:
            if txid in seen_txids:
                continue
            seen_txids.add(txid)

        try:
            feats = extract_transaction_features(item)
            if isinstance(txid, str) and txid:
                feats["txid"] = txid
            extracted_rows.append(feats)
        except ValueError as exc:
            skipped_errors.append(f"Record {idx}: {exc}")

    if not extracted_rows:
        empty_df = pd.DataFrame(columns=MODEL_FEATURE_COLUMNS)
        return empty_df, [], skipped_errors

    df = pd.DataFrame(extracted_rows)
    for col in MODEL_FEATURE_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    df = df[MODEL_FEATURE_COLUMNS].apply(pd.to_numeric, errors="coerce")
    return df, extracted_rows, skipped_errors
