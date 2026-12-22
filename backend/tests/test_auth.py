"""Tests for Module 1: User Authentication & Protected Routes."""

from app.database import COLLECTION_USERS


def test_register_login_and_me(client, isolated_db_and_state):
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "admin_user",
            "email": "admin@bitguard.edu",
            "full_name": "Admin User",
            "password": "SecurePass987!",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["email"] == "admin@bitguard.edu"
    assert "password" not in data
    assert "password_hash" not in data

    # Verify plain-text password is never stored in MongoDB
    stored = isolated_db_and_state[COLLECTION_USERS].find_one({"email": "admin@bitguard.edu"})
    assert stored is not None
    assert stored["password_hash"] != "SecurePass987!"
    assert stored["password_hash"].startswith("$2")

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "username": "other_user",
            "email": "admin@bitguard.edu",
            "full_name": "Dup User",
            "password": "SecurePass987!",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "admin@bitguard.edu", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login returns JWT
    login = client.post(
        "/api/auth/login",
        json={"email": "admin@bitguard.edu", "password": "SecurePass987!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "admin_user"


def test_protected_routes_require_jwt(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/analytics/summary").status_code == 401
    assert client.get("/api/transactions/history").status_code == 401
    assert client.get("/api/alerts").status_code == 401
    assert client.get("/api/analytics/summary", headers={"Authorization": "Bearer bad.token.here"}).status_code == 401
