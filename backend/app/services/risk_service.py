"""Module 6: Configurable Explainable Risk Scoring Engine."""

from typing import Any, Dict, List

from app.config import get_settings


class RiskThresholds:
    """Runtime-configurable risk scoring thresholds."""

    def __init__(self) -> None:
        settings = get_settings()
        self.risk_low_max: int = settings.risk_low_max
        self.risk_medium_max: int = settings.risk_medium_max
        self.high_value_btc_threshold: float = settings.high_value_btc_threshold
        self.high_fee_rate_threshold: float = settings.high_fee_rate_threshold
        self.alert_risk_threshold: int = settings.alert_risk_threshold
        self.allow_offline_demo_fallback: bool = settings.allow_offline_demo_fallback

    def to_dict(self) -> Dict[str, Any]:
        return {
            "risk_low_max": self.risk_low_max,
            "risk_medium_max": self.risk_medium_max,
            "high_value_btc_threshold": self.high_value_btc_threshold,
            "high_fee_rate_threshold": self.high_fee_rate_threshold,
            "alert_risk_threshold": self.alert_risk_threshold,
            "allow_offline_demo_fallback": self.allow_offline_demo_fallback,
        }

    def update(self, data: Dict[str, Any]) -> Dict[str, Any]:
        low_max = int(data.get("risk_low_max", self.risk_low_max))
        med_max = int(data.get("risk_medium_max", self.risk_medium_max))
        if low_max >= med_max:
            raise ValueError("'risk_low_max' must be strictly less than 'risk_medium_max'.")
        self.risk_low_max = low_max
        self.risk_medium_max = med_max
        self.high_value_btc_threshold = float(
            data.get("high_value_btc_threshold", self.high_value_btc_threshold)
        )
        self.high_fee_rate_threshold = float(
            data.get("high_fee_rate_threshold", self.high_fee_rate_threshold)
        )
        self.alert_risk_threshold = int(
            data.get("alert_risk_threshold", self.alert_risk_threshold)
        )
        if "allow_offline_demo_fallback" in data:
            self.allow_offline_demo_fallback = bool(data["allow_offline_demo_fallback"])
        return self.to_dict()


risk_config = RiskThresholds()


def calculate_risk_score(
    features: Dict[str, Any],
    anomaly_result: Dict[str, Any],
    thresholds: RiskThresholds = risk_config,
) -> Dict[str, Any]:
    """
    Compute an explainable risk score (0-100) combining AI anomaly score with
    multi-factor blockchain heuristics.

    Note: Transaction amount alone never triggers High risk by design, preventing
    false positives on routine large institutional or cold-storage transfers.
    """
    reasons: List[str] = []
    score = 0.0

    # 1. AI Anomaly contribution (up to 45 points)
    anom_score = float(anomaly_result.get("anomaly_score", 0.0))
    ai_points = min(45.0, anom_score * 45.0)
    score += ai_points
    if anomaly_result.get("prediction") == "Anomaly":
        reasons.append(
            f"Isolation Forest flagged statistical outlier pattern (anomaly score {anom_score:.2f})."
        )

    # 2. Fee rate elevation (up to 20 points)
    fee_rate = float(features.get("fee_rate_sat_vb", 0.0))
    if fee_rate >= thresholds.high_fee_rate_threshold * 2:
        score += 20
        reasons.append(f"Extreme fee rate ({fee_rate:.1f} sat/vB) far above configured baseline.")
    elif fee_rate >= thresholds.high_fee_rate_threshold:
        score += 12
        reasons.append(
            f"Elevated fee rate ({fee_rate:.1f} sat/vB >= {thresholds.high_fee_rate_threshold:.1f} sat/vB)."
        )

    # 3. Structural input/output complexity (up to 20 points)
    inputs = int(features.get("input_count", 1))
    outputs = int(features.get("output_count", 1))
    vsize = int(features.get("vsize", 100))
    if inputs >= 20 and outputs <= 2:
        score += 18
        reasons.append(f"Heavy UTXO consolidation pattern ({inputs} inputs -> {outputs} outputs).")
    elif outputs >= 20:
        score += 16
        reasons.append(f"Large fan-out distribution ({outputs} outputs in one transaction).")
    elif inputs >= 10 or outputs >= 10 or vsize >= 2500:
        score += 9
        reasons.append(
            f"Elevated structural complexity ({inputs} inputs, {outputs} outputs, {vsize} vB)."
        )

    # 4. Transaction value context (up to 12 points — capped so amount alone never flags High risk)
    amount_btc = float(features.get("amount_btc", 0.0))
    if amount_btc >= thresholds.high_value_btc_threshold * 5:
        score += 12
        reasons.append(
            f"Very large transfer value ({amount_btc:.4f} BTC); requires corroborating factors."
        )
    elif amount_btc >= thresholds.high_value_btc_threshold:
        score += 7
        reasons.append(
            f"Above-threshold transfer value ({amount_btc:.4f} BTC >= {thresholds.high_value_btc_threshold:.2f} BTC)."
        )

    # 5. Optional historical address burst indicator (up to 10 points)
    addr_tx_count = features.get("address_tx_count")
    if addr_tx_count is not None and int(addr_tx_count) >= 500:
        score += 10
        reasons.append(f"High historical address activity ({addr_tx_count} prior transactions).")

    final_score = int(round(max(0.0, min(100.0, score))))

    if final_score <= thresholds.risk_low_max:
        risk_level = "Low"
    elif final_score <= thresholds.risk_medium_max:
        risk_level = "Medium"
    else:
        risk_level = "High"

    if not reasons:
        reasons.append("Transaction metrics fall within normal mempool statistical ranges.")

    return {
        "risk_score": final_score,
        "risk_level": risk_level,
        "reasons": reasons,
    }
