import json
import sys
from pathlib import Path
from flask import current_app, jsonify, request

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
    start_date = (request.args.get("start_date") or "").strip()
    end_date = (request.args.get("end_date") or "").strip()

    where_clauses: list[str] = []
    params: list[object] = []
    if start_date:
        where_clauses.append("SUBSTR(t.created_at, 1, 10) >= ?")
        params.append(start_date[:10])
    if end_date:
        where_clauses.append("SUBSTR(t.created_at, 1, 10) <= ?")
        params.append(end_date[:10])
    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    totals = db.fetch_one(
        f"""
        SELECT
          COUNT(*) AS total_transactions,
          COALESCE(SUM(t.amount), 0.0) AS total_volume_amount,
          COALESCE(AVG(p.fraud_probability_percent), 0.0) AS average_fraud_probability_percent,
          COALESCE(SUM(CASE WHEN p.predicted_class = 0 THEN 1 ELSE 0 END), 0) AS genuine_count,
          COALESCE(SUM(CASE WHEN p.predicted_class = 1 THEN 1 ELSE 0 END), 0) AS fraud_count,
          COALESCE(SUM(CASE WHEN p.risk_level = 'LOW' THEN 1 ELSE 0 END), 0) AS low_risk_count,
          COALESCE(SUM(CASE WHEN p.risk_level = 'MEDIUM' THEN 1 ELSE 0 END), 0) AS medium_risk_count,
          COALESCE(SUM(CASE WHEN p.risk_level = 'HIGH' THEN 1 ELSE 0 END), 0) AS high_risk_count
        FROM transactions t
        JOIN prediction_history p ON p.transaction_id = t.id
        {where_sql}
        """,
        tuple(params),
    )

    daily_rows = db.fetch_all(
        f"""
        SELECT
          SUBSTR(t.created_at, 1, 10) AS date,
          COUNT(*) AS total,
          COALESCE(SUM(CASE WHEN p.predicted_class = 1 THEN 1 ELSE 0 END), 0) AS fraud,
          COALESCE(SUM(CASE WHEN p.risk_level = 'HIGH' THEN 1 ELSE 0 END), 0) AS high_risk
        FROM transactions t
        JOIN prediction_history p ON p.transaction_id = t.id
        {where_sql}
        GROUP BY SUBSTR(t.created_at, 1, 10)
        ORDER BY date ASC
        LIMIT 30
        """,
        tuple(params),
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
            "genuine_count": int(totals["genuine_count"]) if totals else 0,
            "fraud_count": int(totals["fraud_count"]) if totals else 0,
            "total_volume_amount": round(float(totals["total_volume_amount"]), 2) if totals else 0.0,
            "average_fraud_probability_percent": round(
                float(totals["average_fraud_probability_percent"]), 2
            )
            if totals
            else 0.0,
            "average_safe_payment_score": round(
                max(0.0, min(100.0, 100.0 - float(totals["average_fraud_probability_percent"]))),
                2,
            )
            if totals and int(totals["total_transactions"]) > 0
            else 100.0,
            "risk_distribution": {
                "LOW": int(totals["low_risk_count"]) if totals else 0,
                "MEDIUM": int(totals["medium_risk_count"]) if totals else 0,
                "HIGH": int(totals["high_risk_count"]) if totals else 0,
            },
            "daily_series": daily_rows,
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


@api_bp.get("/analytics/models")
@require_auth
def model_analytics():
    """Return real trained model comparison, EDA class distribution, and calibration metrics."""
    meta_path = REPO_ROOT / "ml" / "artifacts" / "model_metadata.json"
    eda_path = REPO_ROOT / "data" / "reports" / "eda" / "eda_summary.json"
    cal_path = REPO_ROOT / "data" / "reports" / "models" / "calibration_report.json"

    metadata = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    eda = json.loads(eda_path.read_text(encoding="utf-8")) if eda_path.exists() else {}
    calibration = json.loads(cal_path.read_text(encoding="utf-8")) if cal_path.exists() else {}

    return jsonify(
        {
            "model_metadata": metadata,
            "class_distribution": eda.get("class_distribution", {}),
            "top_correlated_features": eda.get("top_10_correlated_features", []),
            "calibration": calibration,
        }
    )
