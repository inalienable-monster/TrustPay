"""Probability calibration & provisional threshold evaluation on held-out test data."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "ml"))

MPL_CACHE = REPO_ROOT / "data" / ".mplconfig"
MPL_CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CACHE))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ml.risk_engine import RiskScoringEngine

PROCESSED_DIR = REPO_ROOT / "data" / "processed"
REPORT_DIR = REPO_ROOT / "data" / "reports" / "models"


def evaluate_calibration(n_bins: int = 10) -> dict:
    engine = RiskScoringEngine()
    test_data = np.load(PROCESSED_DIR / "test.npz")
    X_test, y_test = test_data["X"], test_data["y"]

    probs = engine.model.predict_proba(X_test)[:, 1]
    brier_score = float(np.mean((probs - y_test) ** 2))

    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bins_summary = []
    mean_pred = []
    frac_pos = []

    for i in range(n_bins):
        lo, hi = bin_edges[i], bin_edges[i + 1]
        mask = (probs >= lo) & (probs <= hi if i == n_bins - 1 else probs < hi)
        count = int(mask.sum())
        if count > 0:
            avg_p = float(probs[mask].mean())
            emp_p = float(y_test[mask].mean())
            ece += (count / len(probs)) * abs(avg_p - emp_p)
            mean_pred.append(avg_p)
            frac_pos.append(emp_p)
            bins_summary.append(
                {
                    "bin": f"[{lo:.1f}, {hi:.1f}]",
                    "count": count,
                    "mean_predicted_prob": round(avg_p, 6),
                    "observed_fraud_rate": round(emp_p, 6),
                }
            )
        else:
            bins_summary.append(
                {
                    "bin": f"[{lo:.1f}, {hi:.1f}]",
                    "count": 0,
                    "mean_predicted_prob": None,
                    "observed_fraud_rate": None,
                }
            )

    # Evaluate provisional thresholds (Low <= 0.30, Medium 0.30..0.70, High > 0.70)
    low_mask = probs <= 0.30
    med_mask = (probs > 0.30) & (probs <= 0.70)
    high_mask = probs > 0.70

    band_stats = {}
    for name, mask in [("LOW", low_mask), ("MEDIUM", med_mask), ("HIGH", high_mask)]:
        cnt = int(mask.sum())
        fraud_cnt = int(y_test[mask].sum()) if cnt > 0 else 0
        band_stats[name] = {
            "count": cnt,
            "fraud_count": fraud_cnt,
            "observed_fraud_rate_percent": round((fraud_cnt / cnt) * 100, 4) if cnt > 0 else 0.0,
        }

    # Reliability diagram
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.5, 5.0), dpi=150)
    ax.plot([0, 1], [0, 1], linestyle="--", color="#94A3B8", label="Perfectly Calibrated")
    ax.plot(mean_pred, frac_pos, marker="o", color="#1D4ED8", linewidth=1.8, label="TrustPay Random Forest")
    ax.set_xlabel("Mean Predicted Fraud Probability")
    ax.set_ylabel("Observed Fraud Fraction")
    ax.set_title(f"Reliability Diagram (Brier={brier_score:.5f}, ECE={ece:.5f})")
    ax.legend(loc="upper left", frameon=True, edgecolor="#CBD5E1")
    ax.grid(True, alpha=0.7)
    fig.tight_layout()
    fig.savefig(REPORT_DIR / "05_calibration_curve.png")
    plt.close(fig)

    report = {
        "brier_score": round(brier_score, 6),
        "expected_calibration_error_ece": round(ece, 6),
        "n_bins": n_bins,
        "provisional_band_evaluation": band_stats,
        "bins": bins_summary,
        "chart": "data/reports/models/05_calibration_curve.png",
    }
    (REPORT_DIR / "calibration_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    print(json.dumps(evaluate_calibration(), indent=2))
