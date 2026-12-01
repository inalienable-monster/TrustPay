import sys
from pathlib import Path
from flask import current_app, jsonify

from . import api_bp
from ..services.auth_service import require_auth

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ml.risk_engine import get_risk_engine  # noqa: E402


@api_bp.get("/analytics/dashboard")
@require_auth
def dashboard_analytics():
    db = current_app.extensions["db"]

    totals = db.fetch_one(
        """
        SELECT
          COUNT(*) AS total_transactions,
          COALESCE(SUM(t.amount), 0.0) AS total_volume_amount,
          COALESCE(AVG(p.fraud_probability_percent), 0.0) AS average_fraud_probability_percent,
          COALESCE(SUM(CASE WHEN p.risk_level = 'LOW' THEN 1 ELSE 0 END), 0) AS low_risk_count,
          COALESCE(SUM(CASE WHEN p.risk_level = 'MEDIUM' THEN 1 ELSE 0 END), 0) AS medium_risk_count,
          COALESCE(SUM(CASE WHEN p.risk_level = 'HIGH' THEN 1 ELSE 0 END), 0) AS high_risk_count
        FROM transactions t
        JOIN prediction_history p ON p.transaction_id = t.id
        """
    )

    alert_counts = db.fetch_one(
        """
        SELECT
          COUNT(*) AS total_alerts,
          COALESCE(SUM(CASE WHEN status = 'OPEN' THEN 1 ELSE 0 END), 0) AS open_alerts_count
        FROM fraud_alerts
        """
    )

    engine = get_risk_engine()
    return jsonify(
        {
            "total_transactions": int(totals["total_transactions"]) if totals else 0,
            "total_volume_amount": round(float(totals["total_volume_amount"]), 2) if totals else 0.0,
            "average_fraud_probability_percent": round(
                float(totals["average_fraud_probability_percent"]), 2
            )
            if totals
            else 0.0,
            "risk_distribution": {
                "LOW": int(totals["low_risk_count"]) if totals else 0,
                "MEDIUM": int(totals["medium_risk_count"]) if totals else 0,
                "HIGH": int(totals["high_risk_count"]) if totals else 0,
            },
            "alerts": {
                "total_alerts": int(alert_counts["total_alerts"]) if alert_counts else 0,
                "open_alerts_count": int(alert_counts["open_alerts_count"]) if alert_counts else 0,
            },
            "model_info": {
                "selected_model": engine.metadata.get("selected_model", "Random Forest"),
                "tuned_threshold": engine.model_decision_threshold,
                "test_metrics": engine.metadata.get("selected_model_test_metrics", {}),
            },
        }
    )
