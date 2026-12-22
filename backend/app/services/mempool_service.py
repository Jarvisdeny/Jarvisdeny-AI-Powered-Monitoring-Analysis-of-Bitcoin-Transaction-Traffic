"""Module 2: Mempool.space Public REST API Client with Timeout, Retry & Rate-Limit Handling."""

from datetime import datetime, timezone
import time
from typing import Any, Dict, List, Optional

import requests

from app.config import get_settings
from app.utils.logger import get_logger

logger = get_logger("bitguard.mempool")


class MempoolAPIError(Exception):
    """Base error for Mempool.space API communication."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


class MempoolTimeoutError(MempoolAPIError):
    def __init__(self, message: str = "Mempool.space API request timed out.") -> None:
        super().__init__(message, status_code=504)


class MempoolRateLimitError(MempoolAPIError):
    def __init__(self, message: str = "Mempool.space API rate limit exceeded.") -> None:
        super().__init__(message, status_code=429)


class MempoolNotFoundError(MempoolAPIError):
    def __init__(self, message: str = "Requested Bitcoin resource was not found.") -> None:
        super().__init__(message, status_code=404)


class MempoolService:
    """Service layer wrapping Mempool.space public REST API."""

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "BitGuardAI/1.0 (Educational Monitor)"})
        self.last_status: Dict[str, Any] = {
            "connected": None,
            "last_checked_at": None,
            "last_error": None,
        }

    def _request_json(self, endpoint: str) -> Any:
        settings = get_settings()
        url = f"{settings.mempool_api_base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        max_retries = max(1, settings.mempool_max_retries)
        timeout = max(2, settings.mempool_timeout_seconds)

        last_exc: Optional[Exception] = None
        for attempt in range(max_retries):
            try:
                response = self.session.get(url, timeout=timeout)
                if response.status_code == 200:
                    self.last_status = {
                        "connected": True,
                        "last_checked_at": datetime.now(timezone.utc).isoformat(),
                        "last_error": None,
                    }
                    return response.json()

                if response.status_code == 404:
                    raise MempoolNotFoundError(f"Resource not found at Mempool.space: {endpoint}")

                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")
                    wait_sec = float(retry_after) if retry_after and retry_after.isdigit() else (2 ** attempt)
                    if attempt < max_retries - 1:
                        logger.warning("Mempool rate limit hit (429). Retrying in %.1fs...", wait_sec)
                        time.sleep(min(wait_sec, 5.0))
                        continue
                    self._record_error("Mempool.space rate limit exceeded (HTTP 429).")
                    raise MempoolRateLimitError()

                if response.status_code >= 500:
                    last_exc = MempoolAPIError(
                        f"Mempool.space server error (HTTP {response.status_code}).", status_code=503
                    )
                else:
                    raise MempoolAPIError(
                        f"Mempool.space returned unexpected HTTP {response.status_code}.",
                        status_code=502,
                    )

            except requests.Timeout as exc:
                last_exc = MempoolTimeoutError()
                logger.warning("Mempool timeout on attempt %d/%d: %s", attempt + 1, max_retries, exc)
            except requests.RequestException as exc:
                last_exc = MempoolAPIError(
                    f"Unable to reach Mempool.space API: {exc.__class__.__name__}", status_code=503
                )
                logger.warning("Mempool network error on attempt %d/%d: %s", attempt + 1, max_retries, exc)

            if attempt < max_retries - 1:
                time.sleep(0.5 * (2 ** attempt))

        self._record_error(str(last_exc) if last_exc else "Unknown Mempool API error")
        if isinstance(last_exc, MempoolAPIError):
            raise last_exc
        raise MempoolAPIError("Failed to fetch data from Mempool.space.", status_code=503)

    def _record_error(self, message: str) -> None:
        self.last_status = {
            "connected": False,
            "last_checked_at": datetime.now(timezone.utc).isoformat(),
            "last_error": message,
        }

    def get_recent_mempool_transactions(self) -> List[Dict[str, Any]]:
        """Fetch recent mempool transactions summary list."""
        data = self._request_json("/mempool/recent")
        if not isinstance(data, list):
            raise MempoolAPIError("Unexpected response format from /mempool/recent.")
        return data

    def get_transaction_details(self, txid: str) -> Dict[str, Any]:
        """Fetch complete transaction details by txid."""
        data = self._request_json(f"/tx/{txid}")
        if not isinstance(data, dict) or "txid" not in data:
            raise MempoolAPIError("Unexpected response format from /tx/{txid}.")
        return data

    def get_mempool_stats(self) -> Dict[str, Any]:
        """Fetch current mempool statistics (count, vsize, total_fee)."""
        data = self._request_json("/mempool")
        return data if isinstance(data, dict) else {}

    def get_recent_blocks(self) -> List[Dict[str, Any]]:
        """Fetch latest mined Bitcoin blocks."""
        data = self._request_json("/blocks")
        return data if isinstance(data, list) else []

    def get_address_info(self, address: str) -> Dict[str, Any]:
        """Fetch public Bitcoin address statistics."""
        data = self._request_json(f"/address/{address}")
        if not isinstance(data, dict) or "address" not in data:
            raise MempoolAPIError("Unexpected response format from /address/{address}.")
        return data

    def get_address_transactions(self, address: str) -> List[Dict[str, Any]]:
        """Fetch recent transactions involving a public Bitcoin address."""
        data = self._request_json(f"/address/{address}/txs")
        return data if isinstance(data, list) else []


def normalize_mempool_tx_payload(raw_tx: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert a Mempool.space /tx/{txid} or /mempool/recent item into canonical raw fields.
    """
    vin = raw_tx.get("vin") or []
    vout = raw_tx.get("vout") or []

    if vout:
        total_out_sat = sum(int(out.get("value", 0) or 0) for out in vout)
    else:
        # /mempool/recent provides 'value' in satoshis without vout array
        total_out_sat = int(raw_tx.get("value", 0) or 0)

    fee_sat = int(raw_tx.get("fee", 0) or 0)
    vsize = int(raw_tx.get("vsize") or max(1, round((raw_tx.get("weight") or 400) / 4)))

    input_count = len(vin) if vin else int(raw_tx.get("input_count", 1) or 1)
    output_count = len(vout) if vout else int(raw_tx.get("output_count", 1) or 1)

    status_obj = raw_tx.get("status") or {}
    confirmed = bool(status_obj.get("confirmed", raw_tx.get("confirmed", False)))
    block_height = status_obj.get("block_height")
    block_time = status_obj.get("block_time")

    tx_timestamp = None
    tx_age_seconds = None
    if isinstance(block_time, (int, float)) and block_time > 0:
        tx_dt = datetime.fromtimestamp(block_time, tz=timezone.utc)
        tx_timestamp = tx_dt
        tx_age_seconds = max(0.0, (datetime.now(timezone.utc) - tx_dt).total_seconds())

    inputs_summary = []
    for item in vin[:10]:
        prevout = item.get("prevout") or {}
        inputs_summary.append(
            {
                "address": prevout.get("scriptpubkey_address") or "Coinbase / Unknown",
                "value_satoshis": int(prevout.get("value", 0) or 0),
            }
        )

    outputs_summary = []
    for item in vout[:10]:
        outputs_summary.append(
            {
                "address": item.get("scriptpubkey_address") or "OP_RETURN / Script",
                "value_satoshis": int(item.get("value", 0) or 0),
            }
        )

    return {
        "txid": raw_tx["txid"],
        "amount_satoshis": total_out_sat,
        "fee_satoshis": fee_sat,
        "vsize": vsize,
        "weight": raw_tx.get("weight"),
        "input_count": max(1, input_count),
        "output_count": max(1, output_count),
        "confirmed": confirmed,
        "block_height": block_height,
        "block_time": block_time,
        "tx_timestamp": tx_timestamp,
        "tx_age_seconds": tx_age_seconds,
        "inputs_summary": inputs_summary,
        "outputs_summary": outputs_summary,
    }


mempool_service = MempoolService()
