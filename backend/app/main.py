"""FastAPI application entry point for BitGuard AI."""

from contextlib import asynccontextmanager
import asyncio
from typing import Any, Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.database import db_manager
from app.ml.detector import anomaly_detector
from app.routes import alerts, ai, analytics, auth, reports, settings as settings_routes, transactions, wallet
from app.services.collector_service import collect_live_transactions
from app.services.mempool_service import MempoolAPIError, mempool_service
from app.utils.logger import get_logger

logger = get_logger("bitguard.main")


async def _background_collector_loop() -> None:
    """Periodic Mempool.space collection loop when enabled."""
    app_settings = get_settings()
    while True:
        await asyncio.sleep(max(15, app_settings.collection_interval_seconds))
        if db_manager.db is None:
            continue
        try:
            await asyncio.to_thread(collect_live_transactions, db_manager.db, 10)
        except MempoolAPIError as exc:
            logger.warning("Scheduled collection skipped: %s", exc)
        except Exception as exc:
            logger.error("Unexpected scheduled collector error: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage startup DB connection, background collector, and clean shutdown."""
    app_settings = get_settings()
    collector_task = None

    if db_manager.db is None:
        try:
            db_manager.connect()
        except PyMongoError:
            logger.warning(
                "MongoDB is not reachable at startup. Configure MONGODB_URI in backend/.env."
            )

    if app_settings.enable_background_collector:
        collector_task = asyncio.create_task(_background_collector_loop())
        logger.info("Background transaction collector started.")

    yield

    if collector_task is not None:
        collector_task.cancel()
        try:
            await collector_task
        except asyncio.CancelledError:
            pass
    db_manager.close()


app_settings = get_settings()

app = FastAPI(
    title="BitGuard AI API",
    description=(
        "AI-Powered Monitoring and Analysis of Bitcoin Transaction Traffic. "
        "Educational anomaly-monitoring platform using Mempool.space and Isolation Forest."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(Exception)
async def safe_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Prevent internal tracebacks or database credentials from leaking to clients."""
    logger.error("Unhandled server error on %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )


@app.get("/health", tags=["Health"])
def health_check() -> Dict[str, Any]:
    """Return service, database, ML model, and Mempool.space status."""
    db_status = db_manager.health_check()
    return {
        "status": "ok",
        "service": "BitGuard AI",
        "database": db_status,
        "ml_model_loaded": bool(anomaly_detector.metadata.get("model_loaded")),
        "mempool_api": mempool_service.last_status,
    }


app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(ai.router)
app.include_router(wallet.router)
app.include_router(alerts.router)
app.include_router(analytics.router)
app.include_router(reports.router)
app.include_router(settings_routes.router)
