"""Training and evaluation dataset generator & loader for BitGuard AI.

Provides a reproducible synthetic benchmark dataset modeled after realistic Bitcoin
mempool transaction distributions (normal retail/batch transfers vs statistical
outliers such as extreme fee spikes, massive fan-in consolidation, or fan-out
batching) so the Isolation Forest model can be trained and evaluated cleanly with
strict train/test separation even before large volumes of live DB history accrue.
"""

from pathlib import Path
from typing import Optional, Tuple

import numpy as np
import pandas as pd

from app.config import ML_DATASETS_DIR
from app.ml.preprocessor import MODEL_FEATURE_COLUMNS, SATOSHIS_PER_BTC


BENCHMARK_CSV_PATH = ML_DATASETS_DIR / "bitcoin_tx_benchmark.csv"


def generate_benchmark_dataset(
    n_samples: int = 1200,
    anomaly_fraction: float = 0.08,
    random_state: int = 42,
    save_path: Optional[Path] = BENCHMARK_CSV_PATH,
) -> pd.DataFrame:
    """
    Create a reproducible, labelled Bitcoin-like transaction feature dataset.

    Labels:
        0 = Normal pattern
        1 = Statistical anomaly pattern (used ONLY for offline evaluation metrics,
            never fed to the unsupervised Isolation Forest during training).
    """
    rng = np.random.default_rng(random_state)
    n_anomalies = max(10, int(round(n_samples * anomaly_fraction)))
    n_normal = n_samples - n_anomalies

    # Normal transactions: log-normal BTC values, typical SegWit sizes & fees
    normal_btc = np.clip(rng.lognormal(mean=-1.8, sigma=1.35, size=n_normal), 0.0001, 18.0)
    normal_inputs = rng.integers(1, 5, size=n_normal)
    normal_outputs = rng.integers(1, 5, size=n_normal)
    normal_vsize = np.clip(
        68 * normal_inputs + 31 * normal_outputs + rng.normal(45, 18, size=n_normal),
        110,
        1800,
    ).astype(int)
    normal_fee_rate = np.clip(rng.lognormal(mean=2.3, sigma=0.55, size=n_normal), 2.0, 65.0)
    normal_fee_sat = np.maximum(150, (normal_vsize * normal_fee_rate).astype(int))
    normal_age = np.clip(rng.exponential(scale=420.0, size=n_normal), 5.0, 7200.0)
    normal_addr_tx = rng.integers(1, 120, size=n_normal)

    # Anomalous transactions: distinct structural / economic outliers
    # Mix of (a) extreme value + high fee, (b) massive fan-in consolidation, (c) massive fan-out batch
    third = n_anomalies // 3
    rem = n_anomalies - 2 * third

    anom_btc = np.concatenate([
        rng.uniform(25.0, 220.0, size=third),
        rng.uniform(0.5, 45.0, size=third),
        rng.uniform(5.0, 120.0, size=rem),
    ])
    anom_inputs = np.concatenate([
        rng.integers(1, 6, size=third),
        rng.integers(25, 140, size=third),
        rng.integers(2, 12, size=rem),
    ])
    anom_outputs = np.concatenate([
        rng.integers(1, 4, size=third),
        rng.integers(1, 3, size=third),
        rng.integers(25, 120, size=rem),
    ])
    anom_vsize = np.clip(
        68 * anom_inputs + 31 * anom_outputs + rng.normal(120, 40, size=n_anomalies),
        220,
        18000,
    ).astype(int)
    anom_fee_rate = np.concatenate([
        rng.uniform(140.0, 480.0, size=third),
        rng.uniform(35.0, 180.0, size=third),
        rng.uniform(90.0, 320.0, size=rem),
    ])
    anom_fee_sat = (anom_vsize * anom_fee_rate).astype(int)
    anom_age = rng.uniform(0.5, 120.0, size=n_anomalies)
    anom_addr_tx = np.concatenate([
        rng.integers(400, 5000, size=third),
        rng.integers(150, 2000, size=third),
        rng.integers(300, 4000, size=rem),
    ])

    def _build_frame(
        btc: np.ndarray,
        fee_sat: np.ndarray,
        fee_rate: np.ndarray,
        vsize: np.ndarray,
        inp: np.ndarray,
        out: np.ndarray,
        age: np.ndarray,
        addr_tx: np.ndarray,
        label: int,
    ) -> pd.DataFrame:
        satoshis = np.round(btc * SATOSHIS_PER_BTC).astype(np.int64)
        return pd.DataFrame(
            {
                "amount_satoshis": satoshis,
                "amount_btc": np.round(satoshis / SATOSHIS_PER_BTC, 8),
                "fee_satoshis": fee_sat.astype(np.int64),
                "fee_rate_sat_vb": np.round(fee_sat / vsize, 4),
                "vsize": vsize.astype(np.int64),
                "input_count": inp.astype(np.int64),
                "output_count": out.astype(np.int64),
                "io_ratio": np.round(inp / out, 4),
                "tx_age_seconds": np.round(age, 2),
                "address_tx_count": addr_tx.astype(np.int64),
                "label": label,
            }
        )

    df_norm = _build_frame(
        normal_btc,
        normal_fee_sat,
        normal_fee_rate,
        normal_vsize,
        normal_inputs,
        normal_outputs,
        normal_age,
        normal_addr_tx,
        label=0,
    )
    df_anom = _build_frame(
        anom_btc,
        anom_fee_sat,
        anom_fee_rate,
        anom_vsize,
        anom_inputs,
        anom_outputs,
        anom_age,
        anom_addr_tx,
        label=1,
    )

    df = pd.concat([df_norm, df_anom], ignore_index=True)
    df = df.sample(frac=1.0, random_state=random_state).reset_index(drop=True)

    if save_path is not None:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(save_path, index=False)

    return df


def load_or_create_benchmark_dataset() -> Tuple[pd.DataFrame, str]:
    """Load existing benchmark CSV or create it if absent."""
    if BENCHMARK_CSV_PATH.exists():
        df = pd.read_csv(BENCHMARK_CSV_PATH)
        required = set(MODEL_FEATURE_COLUMNS + ["label"])
        if required.issubset(set(df.columns)) and len(df) >= 100:
            return df, str(BENCHMARK_CSV_PATH)
    df = generate_benchmark_dataset()
    return df, str(BENCHMARK_CSV_PATH)
