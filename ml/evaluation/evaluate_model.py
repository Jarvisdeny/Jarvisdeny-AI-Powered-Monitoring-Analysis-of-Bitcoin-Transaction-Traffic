"""Standalone ML evaluation inspection script for BitGuard AI."""

from pathlib import Path
import json
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.detector import AnomalyDetector


def main() -> None:
    detector = AnomalyDetector()
    print("=== Model Status ===")
    print(json.dumps(detector.metadata, indent=2))
    print("\n=== Evaluation Metrics ===")
    print(json.dumps(detector.metrics, indent=2))


if __name__ == "__main__":
    main()
