"""Module 5: Isolation Forest Anomaly Detection Engine with Joblib persistence."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.config import ML_EVALUATION_DIR, ML_MODELS_DIR
from app.ml.dataset import load_or_create_benchmark_dataset
from app.ml.preprocessor import MODEL_FEATURE_COLUMNS, extract_transaction_features
from app.utils.logger import get_logger

logger = get_logger("bitguard.ml.detector")

DEFAULT_MODEL_PATH = ML_MODELS_DIR / "isolation_forest_pipeline.joblib"
DEFAULT_METADATA_PATH = ML_MODELS_DIR / "model_metadata.json"
DEFAULT_METRICS_PATH = ML_EVALUATION_DIR / "evaluation_metrics.json"

MINIMUM_TRAINING_SAMPLES = 30


class AnomalyDetector:
    """Wraps Scikit-learn Isolation Forest with preprocessing, persistence, and fallback."""

    def __init__(
        self,
        model_path: Path = DEFAULT_MODEL_PATH,
        metadata_path: Path = DEFAULT_METADATA_PATH,
        metrics_path: Path = DEFAULT_METRICS_PATH,
    ) -> None:
        self.model_path = model_path
        self.metadata_path = metadata_path
        self.metrics_path = metrics_path
        self.pipeline: Optional[Pipeline] = None
        self.metadata: Dict[str, Any] = {
            "model_loaded": False,
            "model_type": "IsolationForest",
            "training_samples": 0,
            "contamination": 0.08,
            "n_estimators": 150,
            "feature_names": MODEL_FEATURE_COLUMNS,
            "trained_at": None,
            "dataset_source": None,
            "minimum_samples_required": MINIMUM_TRAINING_SAMPLES,
        }
        self.metrics: Dict[str, Any] = {
            "available": False,
            "evaluation_type": "None",
            "precision": None,
            "recall": None,
            "f1_score": None,
            "accuracy": None,
            "confusion_matrix": None,
            "test_samples": 0,
            "notes": "Model has not been evaluated yet.",
            "evaluated_at": None,
        }
        self._load_existing()

    def _load_existing(self) -> None:
        """Load persisted Joblib model and metadata if present."""
        if self.model_path.exists():
            try:
                self.pipeline = joblib.load(self.model_path)
                if self.metadata_path.exists():
                    self.metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
                self.metadata["model_loaded"] = True
                if self.metrics_path.exists():
                    self.metrics = json.loads(self.metrics_path.read_text(encoding="utf-8"))
                logger.info("Loaded Isolation Forest model from %s", self.model_path)
            except Exception as exc:
                logger.warning("Failed to load persisted model: %s", exc)
                self.pipeline = None
                self.metadata["model_loaded"] = False

    def train(
        self,
        db_transactions: Optional[List[Dict[str, Any]]] = None,
        dataset_source: str = "hybrid",
        contamination: float = 0.08,
        n_estimators: int = 150,
        random_state: int = 42,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Train Isolation Forest with strict train/test split and evaluate metrics.

        Raises ValueError if database-only mode is requested with insufficient samples.
        """
        db_df = pd.DataFrame()
        if db_transactions:
            rows = []
            for tx in db_transactions:
                try:
                    feats = extract_transaction_features(tx)
                    rows.append(feats)
                except ValueError:
                    continue
            if rows:
                db_df = pd.DataFrame(rows)
                for col in MODEL_FEATURE_COLUMNS:
                    if col not in db_df.columns:
                        db_df[col] = np.nan

        if dataset_source == "database":
            if len(db_df) < MINIMUM_TRAINING_SAMPLES:
                raise ValueError(
                    f"Insufficient training data in database: found {len(db_df)} valid "
                    f"transactions, minimum {MINIMUM_TRAINING_SAMPLES} required."
                )
            train_df, test_df = train_test_split(db_df[MODEL_FEATURE_COLUMNS], test_size=0.2, random_state=random_state)
            y_test = None
            source_label = f"MongoDB historical transactions ({len(db_df)} records)"
        else:
            bench_df, bench_path = load_or_create_benchmark_dataset()
            X_bench = bench_df[MODEL_FEATURE_COLUMNS]
            y_bench = bench_df["label"].astype(int)

            # Strict separation: stratified split on benchmark dataset
            X_train_bench, X_test_bench, _, y_test = train_test_split(
                X_bench,
                y_bench,
                test_size=0.25,
                stratify=y_bench,
                random_state=random_state,
            )

            if dataset_source == "hybrid" and len(db_df) >= 10:
                train_df = pd.concat([X_train_bench, db_df[MODEL_FEATURE_COLUMNS]], ignore_index=True)
                source_label = f"Hybrid (Benchmark + {len(db_df)} MongoDB records)"
            else:
                train_df = X_train_bench
                source_label = f"Benchmark dataset ({Path(bench_path).name})"
            test_df = X_test_bench

        if len(train_df) < MINIMUM_TRAINING_SAMPLES:
            raise ValueError(
                f"Insufficient training samples ({len(train_df)}). Minimum required: {MINIMUM_TRAINING_SAMPLES}."
            )

        pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                (
                    "model",
                    IsolationForest(
                        n_estimators=n_estimators,
                        contamination=contamination,
                        random_state=random_state,
                        n_jobs=-1,
                    ),
                ),
            ]
        )

        # Unsupervised fit on training features only (never uses labels)
        pipeline.fit(train_df[MODEL_FEATURE_COLUMNS])
        self.pipeline = pipeline

        now_iso = datetime.now(timezone.utc).isoformat()
        self.metadata = {
            "model_loaded": True,
            "model_type": "IsolationForest",
            "training_samples": int(len(train_df)),
            "contamination": float(contamination),
            "n_estimators": int(n_estimators),
            "feature_names": MODEL_FEATURE_COLUMNS,
            "trained_at": now_iso,
            "dataset_source": source_label,
            "minimum_samples_required": MINIMUM_TRAINING_SAMPLES,
        }

        # Evaluate on strictly held-out test set
        if y_test is not None and len(test_df) > 0:
            raw_preds = pipeline.predict(test_df[MODEL_FEATURE_COLUMNS])
            # IsolationForest outputs -1 for anomaly, 1 for normal
            y_pred = np.where(raw_preds == -1, 1, 0)
            cm = confusion_matrix(y_test, y_pred, labels=[0, 1]).tolist()
            self.metrics = {
                "available": True,
                "evaluation_type": "Held-out Labelled Benchmark Test Split",
                "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
                "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
                "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
                "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
                "confusion_matrix": cm,
                "test_samples": int(len(test_df)),
                "notes": (
                    "Evaluated on held-out synthetic benchmark split strictly separated from training data. "
                    "Unsupervised anomaly detections indicate statistical outliers, not verified criminal activity."
                ),
                "evaluated_at": now_iso,
            }
        else:
            raw_preds = pipeline.predict(test_df[MODEL_FEATURE_COLUMNS])
            anom_rate = float(np.mean(raw_preds == -1))
            self.metrics = {
                "available": True,
                "evaluation_type": "Unsupervised Held-out Database Split (No Ground Truth Labels)",
                "precision": None,
                "recall": None,
                "f1_score": None,
                "accuracy": None,
                "confusion_matrix": None,
                "test_samples": int(len(test_df)),
                "notes": (
                    f"No ground-truth labels in live database records. Held-out outlier rate: {anom_rate:.2%}."
                ),
                "evaluated_at": now_iso,
            }

        self._persist()
        return self.metadata, self.metrics

    def _persist(self) -> None:
        """Save trained pipeline, metadata, and evaluation metrics to disk."""
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        self.metrics_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.pipeline, self.model_path)
        self.metadata_path.write_text(json.dumps(self.metadata, indent=2), encoding="utf-8")
        self.metrics_path.write_text(json.dumps(self.metrics, indent=2), encoding="utf-8")

    def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict Normal or Anomaly for extracted transaction features.

        Falls back to deterministic statistical rule heuristic if the model is not trained
        or has insufficient training samples.
        """
        if (
            self.pipeline is None
            or not self.metadata.get("model_loaded")
            or int(self.metadata.get("training_samples", 0)) < MINIMUM_TRAINING_SAMPLES
        ):
            return self._fallback_predict(features)

        row_df = pd.DataFrame([{col: features.get(col, np.nan) for col in MODEL_FEATURE_COLUMNS}])
        raw_pred = int(self.pipeline.predict(row_df)[0])
        # decision_function: positive = normal/inlier, negative = anomaly/outlier
        decision_val = float(self.pipeline.decision_function(row_df)[0])

        # Map decision_function into a 0..1 normalized anomaly score (higher = more anomalous)
        # Typical IsolationForest decision values lie roughly in [-0.35, 0.35]
        normalized = float(np.clip(0.5 - (decision_val * 1.6), 0.0, 1.0))

        return {
            "prediction": "Anomaly" if raw_pred == -1 else "Normal",
            "anomaly_score": round(normalized, 4),
            "raw_decision_score": round(decision_val, 4),
            "used_fallback": False,
            "fallback_reason": None,
        }

    def _fallback_predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Heuristic fallback when ML model is untrained or lacks sufficient data."""
        score = 0.1
        if features["amount_btc"] >= 10.0:
            score += 0.25
        if features["fee_rate_sat_vb"] >= 100.0:
            score += 0.25
        if features["input_count"] >= 20 or features["output_count"] >= 20:
            score += 0.25
        if features["vsize"] >= 3000:
            score += 0.15

        score = min(0.99, score)
        prediction = "Anomaly" if score >= 0.6 else "Normal"
        return {
            "prediction": prediction,
            "anomaly_score": round(score, 4),
            "raw_decision_score": None,
            "used_fallback": True,
            "fallback_reason": (
                "Isolation Forest model not yet trained with sufficient samples; "
                "using deterministic statistical threshold fallback."
            ),
        }


anomaly_detector = AnomalyDetector()
