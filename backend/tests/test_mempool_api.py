"""Tests for Module 2 & 3: Mempool.space API, Timeout, Rate Limit, Duplicates & Tx Lookup."""

from unittest.mock import MagicMock

import requests

from app.services.mempool_service import (
    MempoolAPIError,
    MempoolRateLimitError,
    MempoolTimeoutError,
    mempool_service,
)


SAMPLE_TXID = "a" * 64
SAMPLE_RECENT = [{"txid": SAMPLE_TXID, "fee": 3500, "vsize": 210, "value": 150_000_000}]
SAMPLE_FULL_TX = {
    "txid": SAMPLE_TXID,
    "fee": 3500,
    "weight": 840,
    "vin": [{"prevout": {"scriptpubkey_address": "bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh", "value": 150_003_500}}],
    "vout": [{"scriptpubkey_address": "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", "value": 150_000_000}],
    "status": {"confirmed": False},
}


def test_live_collection_and_duplicate_prevention(client, auth_headers, monkeypatch):
    monkeypatch.setattr(mempool_service, "get_recent_mempool_transactions", lambda: SAMPLE_RECENT)
    monkeypatch.setattr(mempool_service, "get_mempool_stats", lambda: {"count": 12000, "vsize": 9500000})
    monkeypatch.setattr(mempool_service, "get_transaction_details", lambda txid: SAMPLE_FULL_TX)

    # First collection inserts 1 record
    res1 = client.get("/api/transactions/live", headers=auth_headers)
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1["inserted_count"] == 1
    assert body1["duplicate_count"] == 0
    assert body1["transactions"][0]["amount_btc"] == 1.5

    # Second collection with same txid prevents duplicate
    res2 = client.get("/api/transactions/live", headers=auth_headers)
    assert res2.status_code == 200
    body2 = res2.json()
    assert body2["inserted_count"] == 0
    assert body2["duplicate_count"] == 1

    # History returns exactly 1 record
    hist = client.get("/api/transactions/history", headers=auth_headers)
    assert hist.status_code == 200
    assert hist.json()["total"] == 1


def test_invalid_txid_rejected(client, auth_headers):
    res = client.get("/api/transactions/not-a-valid-txid", headers=auth_headers)
    assert res.status_code == 400


def test_mempool_timeout_and_unavailable(client, auth_headers, monkeypatch):
    def raise_timeout():
        raise MempoolTimeoutError()

    monkeypatch.setattr(mempool_service, "get_recent_mempool_transactions", raise_timeout)
    res = client.get("/api/transactions/live", headers=auth_headers)
    assert res.status_code == 504

    def raise_unavailable():
        raise MempoolAPIError("Mempool unreachable", status_code=503)

    monkeypatch.setattr(mempool_service, "get_recent_mempool_transactions", raise_unavailable)
    res2 = client.get("/api/transactions/live", headers=auth_headers)
    assert res2.status_code == 503


def test_mempool_rate_limit_retry_exhaustion(monkeypatch):
    resp_429 = MagicMock()
    resp_429.status_code = 429
    resp_429.headers = {"Retry-After": "0"}
    monkeypatch.setattr(mempool_service.session, "get", lambda *args, **kwargs: resp_429)

    try:
        mempool_service.get_recent_mempool_transactions()
        assert False, "Expected MempoolRateLimitError"
    except MempoolRateLimitError as exc:
        assert exc.status_code == 429

    def raise_req_timeout(*args, **kwargs):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(mempool_service.session, "get", raise_req_timeout)
    try:
        mempool_service.get_mempool_stats()
        assert False, "Expected MempoolTimeoutError"
    except MempoolTimeoutError as exc:
        assert exc.status_code == 504
