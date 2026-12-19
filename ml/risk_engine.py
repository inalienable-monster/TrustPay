"""Reusable TrustPay Risk Scoring Engine.

Loads the trained fraud detection model and the exact saved preprocessing
pipeline, validates incoming transaction payloads, computes calibrated fraud
probabilities, maps scores into configurable risk bands (Low / Medium / High),
and returns decision-support recommendations with explicit model limitations.

IMPORTANT: Predictions are decision-support signals only and must never be
used to automatically decline real financial transactions without review.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "ml"))

from ml.preprocess import FEATURE_COLUMNS, TrustPayPreprocessor  # noqa: E402

DEFAULT_MODEL_PATH = REPO_ROOT / "ml" / "artifacts" / "fraud_model.joblib"
DEFAULT_PREPROCESSOR_PATH = REPO_ROOT / "ml" / "artifacts" / "preprocessor.joblib"
DEFAULT_METADATA_PATH = REPO_ROOT / "ml" / "artifacts" / "model_metadata.json"


class TransactionValidationError(ValueError):
    """Raised when an incoming transaction fails schema or value validation."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


@dataclass(frozen=True)
class RiskThresholds:
    """Configurable probability cutoffs (expressed as probabilities in [0, 1]).

    Provisional defaults:
      - Low Risk:    0% to 30%       (0.00 <= p <= 0.30)
      - Medium Risk: > 30% to 70%    (0.30 <  p <= 0.70)
      - High Risk:   > 70%           (0.70 <  p <= 1.00)
    """

    low_max: float = 0.30
    medium_max: float = 0.70

    def __post_init__(self) -> None:
        if not (0.0 < self.low_max < self.medium_max < 1.0):
            raise ValueError(
                "RiskThresholds must satisfy 0.0 < low_max < medium_max < 1.0"
            )


MODEL_LIMITATIONS = [
    "Trained on the historical ULB European credit card dataset (2-day window, PCA-anonymized V1-V28); merchant, device, IP, and customer velocity context are absent.",
    "Provisional risk bands (Low 0-30%, Medium >30-70%, High >70%) are starting baselines and must be calibrated against live chargeback outcomes.",
    "Tree-ensemble probabilities may exhibit mild calibration drift under class-imbalanced SMOTE training; treat scores as decision-support signals, not automated decline triggers.",
]

SUGGESTED_ACTIONS = {
    "LOW": "APPROVE_STANDARD_MONITORING (decision-support: low fraud likelihood; no friction required)",
    "MEDIUM": "QUEUE_FOR_ANALYST_REVIEW (decision-support: elevated risk; request step-up verification or analyst check)",
    "HIGH": "ESCALATE_MANUAL_REVIEW (decision-support: high fraud likelihood; do not auto-decline without human/policy confirmation)",
}


def validate_transaction_payload(payload: Any) -> dict[str, float]:
    """Validate and coerce an incoming transaction dict into clean floats."""
    if not isinstance(payload, dict):
        raise TransactionValidationError(["Transaction payload must be a JSON object."])

    errors: list[str] = []
    cleaned: dict[str, float] = {}

    for col in FEATURE_COLUMNS:
        if col not in payload or payload[col] is None:
            errors.append(f"Missing required field '{col}'.")
            continue

        raw_val = payload[col]
        if isinstance(raw_val, bool):
            errors.append(f"Field '{col}' must be numeric, not boolean.")
            continue

        try:
            num = float(raw_val)
        except (TypeError, ValueError):
            errors.append(f"Field '{col}' must be a valid number (got {raw_val!r}).")
            continue

        if math.isnan(num) or math.isinf(num):
            errors.append(f"Field '{col}' must be finite (got {raw_val!r}).")
            continue

        if col == "Amount" and num < 0.0:
            errors.append("Field 'Amount' must be >= 0.0.")
            continue
        if col == "Time" and num < 0.0:
            errors.append("Field 'Time' must be >= 0.0.")
            continue

        cleaned[col] = num

    if errors:
        raise TransactionValidationError(errors)

    return cleaned


class RiskScoringEngine:
    """Reusable risk-scoring service wrapping the trained model and preprocessor."""

    def __init__(
        self,
        model_path: Path = DEFAULT_MODEL_PATH,
        preprocessor_path: Path = DEFAULT_PREPROCESSOR_PATH,
        metadata_path: Path = DEFAULT_METADATA_PATH,
        thresholds: RiskThresholds | None = None,
    ) -> None:
        if not model_path.exists():
            raise FileNotFoundError(f"Trained model not found at {model_path}")
        if not preprocessor_path.exists():
            raise FileNotFoundError(f"Preprocessor not found at {preprocessor_path}")

        self.model = joblib.load(model_path)
        self.preprocessor: TrustPayPreprocessor = joblib.load(preprocessor_path)
        self.metadata: dict[str, Any] = (
            json.loads(metadata_path.read_text(encoding="utf-8"))
            if metadata_path.exists()
            else {}
        )
        self.thresholds = thresholds or RiskThresholds()
        self.model_decision_threshold = float(
            self.metadata.get("tuned_threshold", 0.80)
        )

    def classify_risk(self, probability: float) -> str:
        if probability <= self.thresholds.low_max:
            return "LOW"
        if probability <= self.thresholds.medium_max:
            return "MEDIUM"
        return "HIGH"

    def score_transaction(
        self,
        payload: dict[str, Any],
        thresholds: RiskThresholds | None = None,
    ) -> dict[str, Any]:
        """Validate, preprocess, and score a single transaction."""
        active_thresholds = thresholds or self.thresholds
        cleaned = validate_transaction_payload(payload)
        features = self.preprocessor.transform_record(cleaned)
        prob = float(self.model.predict_proba(features)[0, 1])
        prob = min(max(prob, 0.0), 1.0)

        if prob <= active_thresholds.low_max:
            risk_level = "LOW"
        elif prob <= active_thresholds.medium_max:
            risk_level = "MEDIUM"
        else:
            risk_level = "HIGH"

        predicted_fraud = bool(prob >= self.model_decision_threshold)
        safe_payment_score = round((1.0 - prob) * 100.0, 2)
        safety_verdict = (
            "SAFE" if risk_level == "LOW" else ("CAUTION" if risk_level == "MEDIUM" else "UNSAFE")
        )

        return {
            "fraud_probability": round(prob, 6),
            "fraud_probability_percent": round(prob * 100.0, 2),
            "safe_payment_score": safe_payment_score,
            "safety_verdict": safety_verdict,
            "predicted_class": 1 if predicted_fraud else 0,
            "predicted_label": "FRAUD_SIGNAL" if predicted_fraud else "GENUINE_SIGNAL",
            "model_decision_threshold": self.model_decision_threshold,
            "risk_level": risk_level,
            "suggested_action": SUGGESTED_ACTIONS[risk_level],
            "auto_decline_enabled": False,
            "thresholds_used": asdict(active_thresholds),
            "model_info": {
                "selected_model": self.metadata.get("selected_model", "Random Forest"),
                "pr_auc": self.metadata.get("selected_model_test_metrics", {}).get("pr_auc"),
                "roc_auc": self.metadata.get("selected_model_test_metrics", {}).get("roc_auc"),
            },
            "limitations": MODEL_LIMITATIONS,
        }


_DEFAULT_ENGINE: RiskScoringEngine | None = None


def get_risk_engine() -> RiskScoringEngine:
    """Return a cached RiskScoringEngine instance for backend reuse."""
    global _DEFAULT_ENGINE
    if _DEFAULT_ENGINE is None:
        _DEFAULT_ENGINE = RiskScoringEngine()
    return _DEFAULT_ENGINE


def score_transaction(
    payload: dict[str, Any],
    thresholds: RiskThresholds | None = None,
) -> dict[str, Any]:
    """Convenience function to score a transaction using the default engine."""
    return get_risk_engine().score_transaction(payload, thresholds=thresholds)
