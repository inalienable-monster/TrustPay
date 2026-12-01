import csv
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from ml.preprocess import FEATURE_COLUMNS
from ml.risk_engine import (
    RiskScoringEngine,
    RiskThresholds,
    TransactionValidationError,
    score_transaction,
)


def _sample_record(amount: float = 25.0) -> dict[str, float]:
    rec = {col: 0.0 for col in FEATURE_COLUMNS}
    rec["Time"] = 84723.5
    rec["Amount"] = amount
    return rec


def _find_real_examples_by_band(engine: RiskScoringEngine) -> dict[str, dict[str, float]]:
    """Find one real transaction from creditcard.csv for each risk band."""
    raw_csv = REPO_ROOT / "data" / "raw" / "creditcard.csv"
    found: dict[str, dict[str, float]] = {}

    with raw_csv.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            record = {col: float(row[col]) for col in FEATURE_COLUMNS}
            res = engine.score_transaction(record)
            band = res["risk_level"]
            if band not in found:
                found[band] = record
            if len(found) == 3:
                break
    return found


def test_all_three_risk_categories_from_real_data():
    engine = RiskScoringEngine()
    examples = _find_real_examples_by_band(engine)
    assert set(examples.keys()) == {"LOW", "MEDIUM", "HIGH"}

    low_res = engine.score_transaction(examples["LOW"])
    assert low_res["risk_level"] == "LOW"
    assert 0.0 <= low_res["fraud_probability"] <= 0.30
    assert low_res["auto_decline_enabled"] is False
    assert len(low_res["limitations"]) >= 1

    med_res = engine.score_transaction(examples["MEDIUM"])
    assert med_res["risk_level"] == "MEDIUM"
    assert 0.30 < med_res["fraud_probability"] <= 0.70
    assert "REVIEW" in med_res["suggested_action"]

    high_res = engine.score_transaction(examples["HIGH"])
    assert high_res["risk_level"] == "HIGH"
    assert high_res["fraud_probability"] > 0.70
    assert high_res["auto_decline_enabled"] is False
    assert "ESCALATE" in high_res["suggested_action"]


def test_configurable_thresholds():
    engine = RiskScoringEngine()
    rec = _sample_record()
    custom = RiskThresholds(low_max=0.01, medium_max=0.05)
    res = engine.score_transaction(rec, thresholds=custom)
    assert res["thresholds_used"] == {"low_max": 0.01, "medium_max": 0.05}

    with pytest.raises(ValueError):
        RiskThresholds(low_max=0.8, medium_max=0.5)


def test_invalid_transaction_inputs_raise_validation_error():
    # Missing field
    bad_missing = _sample_record()
    del bad_missing["V14"]
    with pytest.raises(TransactionValidationError) as exc_info:
        score_transaction(bad_missing)
    assert any("V14" in e for e in exc_info.value.errors)

    # Negative amount
    bad_neg = _sample_record(amount=-10.0)
    with pytest.raises(TransactionValidationError):
        score_transaction(bad_neg)

    # NaN / Inf / non-numeric / boolean
    for bad_val in (float("nan"), float("inf"), "not-a-number", True):
        bad_rec = _sample_record()
        bad_rec["V1"] = bad_val  # type: ignore[assignment]
        with pytest.raises(TransactionValidationError):
            score_transaction(bad_rec)

    # Non-dict payload
    with pytest.raises(TransactionValidationError):
        score_transaction(["invalid"])  # type: ignore[arg-type]


def test_consistent_preprocessing_between_training_and_prediction():
    engine = RiskScoringEngine()
    rec = _sample_record(amount=149.95)
    res = engine.score_transaction(rec)

    scaled = engine.preprocessor.transform_record(rec)
    direct_prob = float(engine.model.predict_proba(scaled)[0, 1])
    assert np.isclose(res["fraud_probability"], round(direct_prob, 6))
