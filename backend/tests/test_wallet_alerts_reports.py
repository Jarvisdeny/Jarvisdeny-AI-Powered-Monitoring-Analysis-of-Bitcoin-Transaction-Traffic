"""Tests for Module 7, 8, 9, and 10: Wallet Validation, Alerts, Analytics & Reports."""

from app.services.collector_service import analyze_and_store_transaction
from app.services.mempool_service import mempool_service
from app.utils.btc_validators import validate_bitcoin_address


def test_bitcoin_address_validator():
    # Genesis address (P2PKH)
    ok1, t1 = validate_bitcoin_address("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")
    assert ok1 and "P2PKH" in t1

    # Valid Bech32 SegWit address
    ok2, t2 = validate_bitcoin_address("bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4")
    assert ok2 and "Bech32" in t2

    # Invalid checksum
    ok_bad, _ = validate_bitcoin_address("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNb")
    assert not ok_bad

    # Random invalid text
    ok_bad2, _ = validate_bitcoin_address("not_a_btc_address")
    assert not ok_bad2


def test_wallet_endpoint_validation_and_analysis(client, auth_headers, monkeypatch):
    bad = client.get("/api/wallet/invalid-wallet-123", headers=auth_headers)
    assert bad.status_code == 400

    valid_addr = "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"
    monkeypatch.setattr(
        mempool_service,
        "get_address_info",
        lambda addr: {
            "address": addr,
            "chain_stats": {
                "funded_txo_sum": 500_000_000,
                "spent_txo_sum": 100_000_000,
                "tx_count": 12,
            },
            "mempool_stats": {"funded_txo_sum": 0, "spent_txo_sum": 0, "tx_count": 1},
        },
    )
    monkeypatch.setattr(mempool_service, "get_address_transactions", lambda addr: [])

    res = client.get(f"/api/wallet/{valid_addr}", headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["confirmed_balance_btc"] == 4.0
    assert body["total_received_btc"] == 5.0
    assert body["total_spent_btc"] == 1.0


def test_alerts_analytics_and_reports(client, auth_headers, isolated_db_and_state):
    # Empty DB analytics & reports should work cleanly without crashing
    empty_sum = client.get("/api/analytics/summary", headers=auth_headers)
    assert empty_sum.status_code == 200
    assert empty_sum.json()["total_transactions"] == 0

    empty_csv = client.get("/api/reports/transactions/csv", headers=auth_headers)
    assert empty_csv.status_code == 200
    assert "BitGuard AI" in empty_csv.text

    empty_pdf = client.get("/api/reports/transactions/pdf", headers=auth_headers)
    assert empty_pdf.status_code == 200
    assert empty_pdf.content.startswith(b"%PDF")

    # Insert an anomalous high-fee/high-fan-in transaction to trigger an alert
    tx_payload = {
        "txid": "f" * 64,
        "amount_satoshis": 3_000_000_000,
        "fee_satoshis": 750_000,
        "vsize": 3200,
        "input_count": 35,
        "output_count": 2,
        "confirmed": False,
    }
    doc, inserted, alerted = analyze_and_store_transaction(isolated_db_and_state, tx_payload)
    assert inserted is True
    assert doc["risk_score"] >= 60
    assert alerted is True

    # Alert listing and triage workflow
    alerts_res = client.get("/api/alerts", headers=auth_headers)
    assert alerts_res.status_code == 200
    alerts = alerts_res.json()["items"]
    assert len(alerts) == 1
    alert_id = alerts[0]["alert_id"]

    ack_res = client.patch(
        f"/api/alerts/{alert_id}/status",
        headers=auth_headers,
        json={"status": "Acknowledged", "notes": "Reviewed by analyst"},
    )
    assert ack_res.status_code == 200
    assert ack_res.json()["status"] == "Acknowledged"
    assert ack_res.json()["acknowledged_by"] == "analyst1"

    alerts_pdf = client.get("/api/reports/alerts/pdf", headers=auth_headers)
    assert alerts_pdf.status_code == 200
    assert alerts_pdf.content.startswith(b"%PDF")

    # Populated analytics summary
    pop_sum = client.get("/api/analytics/summary", headers=auth_headers)
    assert pop_sum.status_code == 200
    assert pop_sum.json()["total_transactions"] == 1
    assert pop_sum.json()["total_alerts"] == 1
