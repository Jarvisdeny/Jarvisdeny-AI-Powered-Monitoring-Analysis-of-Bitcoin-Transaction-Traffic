"""Tests for Database Manager, Indexes, and Health Endpoint."""

from app.database import (
    COLLECTION_ALERTS,
    COLLECTION_TRANSACTIONS,
    COLLECTION_USERS,
    db_manager,
)


def test_database_indexes_and_health(client, isolated_db_and_state):
    health = db_manager.health_check()
    assert health["connected"] is True
    assert health["database"] == "bitguard_test"

    tx_indexes = isolated_db_and_state[COLLECTION_TRANSACTIONS].index_information()
    assert any(idx["key"][0][0] == "txid" and idx.get("unique") for idx in tx_indexes.values())

    alert_indexes = isolated_db_and_state[COLLECTION_ALERTS].index_information()
    assert any(idx["key"][0][0] == "txid" and idx.get("unique") for idx in alert_indexes.values())

    user_indexes = isolated_db_and_state[COLLECTION_USERS].index_information()
    assert any(idx["key"][0][0] == "email" and idx.get("unique") for idx in user_indexes.values())

    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"]["connected"] is True
