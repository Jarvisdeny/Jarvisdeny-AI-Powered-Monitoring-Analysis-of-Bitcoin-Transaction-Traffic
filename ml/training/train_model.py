"""Standalone ML training CLI script for BitGuard AI."""

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.detector import AnomalyDetector


def main() -> None:
    detector = AnomalyDetector()
    metadata, metrics = detector.train(dataset_source="benchmark", contamination=0.08, n_estimators=150)
    print("Training complete:")
    print(f"  Samples trained : {metadata['training_samples']}")
    print(f"  Dataset source  : {metadata['dataset_source']}")
    print(f"  Model saved to  : {detector.model_path}")
    print("Evaluation on held-out split:")
    print(f"  Precision       : {metrics['precision']}")
    print(f"  Recall          : {metrics['recall']}")
    print(f"  F1-score        : {metrics['f1_score']}")
    print(f"  Confusion Matrix: {metrics['confusion_matrix']}")


if __name__ == "__main__":
    main()
