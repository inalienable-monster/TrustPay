"""Transaction scoring & persistence service integrating ml/risk_engine.py."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path
from typing import Any

from flask import current_app

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ml.preprocess import FEATURE_COLUMNS  # noqa: E402
from ml.risk_engine import (  # noqa: E402
    RiskScoringEngine,
    TransactionValidationError,
    get_risk_engine,
)

FORBIDDEN_SENSITIVE_FIELDS = {
    "card_number",
    "pan",
    "cvv",
    "cvc",
    "pin",
    "password",
    "ssn",
    "cardholder_name",
}


class SensitiveDataError(ValueError):
    """Raised when a caller attempts to submit prohibited card/PII fields."""


def score_and_persist_transaction(
    payload: dict[str, Any],
    user: dict[str, Any],
    engine: RiskScoringEngine | None = None,
) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise TransactionValidationError(["Request body must be a JSON object."])

    lowered_keys = {str(k).lower() for k in payload.keys()}
    forbidden_hits = sorted(lowered_keys & FORBIDDEN_SENSITIVE_FIELDS)
    if forbidden_hits:
        raise SensitiveDataError(
            f"Prohibited sensitive fields rejected: {', '.join(forbidden_hits)}. "
            "Never submit raw card numbers, CVV, PINs, or passwords."
        )

    active_engine = engine or get_risk_engine()
    scoring = active_engine.score_transaction(payload)

    tx_ref = str(payload.get("transaction_ref") or f"TXN-{uuid.uuid4().hex[:10].upper()}")
    currency = str(payload.get("currency") or "USD")[:8].upper()
    channel = str(payload.get("channel") or "CARD_ONLINE")[:32].upper()
    merchant_name = str(payload.get("merchant_name") or "General Merchant")[:128]

    pca_features = {col: float(payload[col]) for col in FEATURE_COLUMNS if col.startswith("V")}
    db = current_app.extensions["db"]

    tx_id = db.execute(
        """
        INSERT INTO transactions (
          transaction_ref, time_seconds, amount, currency, channel, merchant_name,
          features_json, created_by_user_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            tx_ref,
            float(payload["Time"]),
            float(payload["Amount"]),
            currency,
            channel,
            merchant_name,
            json.dumps(pca_features),
            user["id"],
        ),
    )

    pred_id = db.execute(
        """
        INSERT INTO prediction_history (
          transaction_id, model_name, fraud_probability, fraud_probability_percent,
          predicted_class, predicted_label, decision_threshold, risk_level,
          suggested_action, auto_decline_enabled, limitations_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            tx_id,
            scoring["model_info"]["selected_model"],
            scoring["fraud_probability"],
            scoring["fraud_probability_percent"],
            scoring["predicted_class"],
            scoring["predicted_label"],
            scoring["model_decision_threshold"],
            scoring["risk_level"],
            scoring["suggested_action"],
            1 if scoring["auto_decline_enabled"] else 0,
            json.dumps(scoring["limitations"]),
        ),
    )

    alert_id: int | None = None
    if scoring["risk_level"] in {"MEDIUM", "HIGH"}:
        alert_id = db.execute(
            """
            INSERT INTO fraud_alerts (transaction_id, prediction_id, risk_level, status)
            VALUES (?, ?, ?, 'OPEN')
            """,
            (tx_id, pred_id, scoring["risk_level"]),
        )

    return {
        "transaction_id": tx_id,
        "transaction_ref": tx_ref,
        "prediction_id": pred_id,
        "alert_id": alert_id,
        "amount": float(payload["Amount"]),
        "currency": currency,
        "channel": channel,
        "merchant_name": merchant_name,
        **scoring,
    }
