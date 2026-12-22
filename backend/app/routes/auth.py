"""Module 1: Authentication API routes."""

from typing import Any, Dict

from fastapi import APIRouter, Depends, status
from pymongo.database import Database

from app.dependencies import get_current_user, get_db
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserProfileResponse,
    UserRegisterRequest,
)
from app.services.auth_service import authenticate_user, register_user
from app.utils.security import rate_limit_auth

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserProfileResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth)],
)
def register(payload: UserRegisterRequest, db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Register a new analyst/admin user."""
    return register_user(
        db=db,
        username=payload.username,
        email=payload.email,
        full_name=payload.full_name,
        password=payload.password,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit_auth)],
)
def login(payload: UserLoginRequest, db: Database = Depends(get_db)) -> Dict[str, Any]:
    """Authenticate credentials and return a JWT access token."""
    return authenticate_user(db=db, email=payload.email, password=payload.password)


@router.get("/me", response_model=UserProfileResponse)
def me(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Return the currently authenticated user's profile."""
    return current_user
