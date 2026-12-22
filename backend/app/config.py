"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ML_MODELS_DIR = PROJECT_ROOT / "ml" / "models"
ML_DATASETS_DIR = PROJECT_ROOT / "ml" / "datasets"
ML_EVALUATION_DIR = PROJECT_ROOT / "ml" / "evaluation"


class Settings(BaseSettings):
    """Centralized settings for BitGuard AI backend."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "BitGuard AI"
    app_env: str = "development"
    debug: bool = False

    # Security
    jwt_secret_key: str = Field(
        default="dev-only-change-this-secret-key-before-production-32bytes",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 120

    # MongoDB
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "bitguard_ai"

    # Mempool.space Public REST API
    mempool_api_base_url: str = "https://mempool.space/api"
    mempool_timeout_seconds: int = 10
    mempool_max_retries: int = 3
    collection_interval_seconds: int = 60
    enable_background_collector: bool = False

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Configurable Risk Thresholds
    risk_low_max: int = 34
    risk_medium_max: int = 69
    high_value_btc_threshold: float = 10.0
    high_fee_rate_threshold: float = 100.0
    alert_risk_threshold: int = 60

    # Offline demo fallback (strictly disabled by default; never masks real errors as live data)
    allow_offline_demo_fallback: bool = False

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
