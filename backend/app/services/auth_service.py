"""Module 1: User Authentication Service."""

from typing import Any, Dict

from fastapi import HTTPException, status
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.config import get_settings
from app.database import COLLECTION_USERS
from app.models.collections import build_user_doc
from app.utils.security import create_access_token, hash_password, verify_password


def register_user(
    db: Database,
    username: str,
    email: str,
    full_name: str,
    password: str,
) -> Dict[str, Any]:
    """Register a new analyst/admin user with bcrypt-hashed password."""
    normalized_email = email.strip().lower()
    existing = db[COLLECTION_USERS].find_one(
        {"$or": [{"email": normalized_email}, {"username": username.strip()}]}
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that email or username already exists.",
        )

    pw_hash = hash_password(password)
    doc = build_user_doc(
        username=username,
        email=normalized_email,
        password_hash=pw_hash,
        full_name=full_name,
        role="admin",
    )
    try:
        db[COLLECTION_USERS].insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that email or username already exists.",
        ) from exc

    doc.pop("_id", None)
    doc.pop("password_hash", None)
    return doc


def authenticate_user(db: Database, email: str, password: str) -> Dict[str, Any]:
    """Authenticate user credentials and issue a JWT token."""
    normalized_email = email.strip().lower()
    user = db[COLLECTION_USERS].find_one({"email": normalized_email})
    if not user or not verify_password(password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )

    settings = get_settings()
    token = create_access_token(
        subject=user["email"],
        extra_claims={"username": user["username"], "role": user.get("role", "admin")},
    )
    user_profile = {
        "username": user["username"],
        "email": user["email"],
        "full_name": user.get("full_name", user["username"]),
        "role": user.get("role", "admin"),
        "created_at": user["created_at"],
    }
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in_minutes": settings.access_token_expire_minutes,
        "user": user_profile,
    }


def get_user_by_email(db: Database, email: str) -> Dict[str, Any]:
    """Fetch public user profile by email."""
    user = db[COLLECTION_USERS].find_one({"email": email.lower()}, {"password_hash": 0, "_id": 0})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user no longer exists.",
        )
    return user
