"""MongoDB connection manager and collection index initialization."""

from typing import Optional

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.utils.logger import get_logger

logger = get_logger("bitguard.database")

COLLECTION_USERS = "users"
COLLECTION_TRANSACTIONS = "transactions"
COLLECTION_ALERTS = "alerts"
COLLECTION_WALLET_ANALYSES = "wallet_analyses"
COLLECTION_MODEL_METADATA = "model_metadata"
COLLECTION_COLLECTION_LOGS = "collection_logs"
COLLECTION_SETTINGS = "app_settings"


class DatabaseManager:
    """Manages PyMongo client lifecycle and database access."""

    def __init__(self) -> None:
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None
        self.last_error: Optional[str] = None

    def connect(self, uri: Optional[str] = None, db_name: Optional[str] = None) -> Database:
        """Connect to MongoDB (Atlas or local) and ensure indexes exist."""
        settings = get_settings()
        target_uri = uri or settings.mongodb_uri
        target_db = db_name or settings.mongodb_db_name

        try:
            self.client = MongoClient(
                target_uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                socketTimeoutMS=10000,
            )
            # Validate connection immediately
            self.client.admin.command("ping")
            self.db = self.client[target_db]
            self.ensure_indexes(self.db)
            self.last_error = None
            logger.info("Connected to MongoDB database '%s'.", target_db)
            return self.db
        except PyMongoError as exc:
            self.last_error = str(exc)
            logger.warning("MongoDB connection failed: %s", exc)
            raise

    def set_database(self, db: Database, client: Optional[MongoClient] = None) -> None:
        """Inject a database instance (used in tests with mongomock or custom clients)."""
        self.client = client
        self.db = db
        self.ensure_indexes(db)
        self.last_error = None

    def ensure_indexes(self, db: Database) -> None:
        """Create required unique and query performance indexes."""
        db[COLLECTION_USERS].create_index([("email", ASCENDING)], unique=True)
        db[COLLECTION_USERS].create_index([("username", ASCENDING)], unique=True)

        db[COLLECTION_TRANSACTIONS].create_index([("txid", ASCENDING)], unique=True)
        db[COLLECTION_TRANSACTIONS].create_index([("collected_at", DESCENDING)])
        db[COLLECTION_TRANSACTIONS].create_index([("risk_level", ASCENDING)])
        db[COLLECTION_TRANSACTIONS].create_index([("prediction", ASCENDING)])

        db[COLLECTION_ALERTS].create_index([("alert_id", ASCENDING)], unique=True)
        db[COLLECTION_ALERTS].create_index([("txid", ASCENDING)], unique=True)
        db[COLLECTION_ALERTS].create_index([("status", ASCENDING)])
        db[COLLECTION_ALERTS].create_index([("created_at", DESCENDING)])

        db[COLLECTION_WALLET_ANALYSES].create_index([("address", ASCENDING)])
        db[COLLECTION_WALLET_ANALYSES].create_index([("analyzed_at", DESCENDING)])

        db[COLLECTION_MODEL_METADATA].create_index([("created_at", DESCENDING)])
        db[COLLECTION_COLLECTION_LOGS].create_index([("timestamp", DESCENDING)])
        db[COLLECTION_SETTINGS].create_index([("key", ASCENDING)], unique=True)

    def health_check(self) -> dict:
        """Return MongoDB connection health without leaking credentials."""
        if self.db is None:
            return {
                "connected": False,
                "database": None,
                "error": self.last_error or "Database client is not initialized.",
            }
        try:
            if self.client is not None:
                self.client.admin.command("ping")
            return {"connected": True, "database": self.db.name, "error": None}
        except PyMongoError as exc:
            self.last_error = str(exc)
            return {"connected": False, "database": self.db.name, "error": "Database unreachable."}

    def close(self) -> None:
        """Close the MongoDB client cleanly."""
        if self.client is not None:
            self.client.close()
            self.client = None
        self.db = None


db_manager = DatabaseManager()
