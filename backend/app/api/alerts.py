from datetime import datetime, timezone
from flask import current_app, g, jsonify, request

from . import api_bp
from ..services.audit_service import log_audit_event
from ..services.auth_service import require_auth

VALID_ALERT_STATUSES = {"OPEN", "IN_REVIEW", "APPROVED", "ESCALATED", "DISMISSED"}


@api_bp.get("/alerts")
@require_auth
def list_alerts():
    db = current_app.extensions["db"]
    status_filter = (request.args.get("status") or "").strip().upper()
    risk_filter = (request.args.get("risk_level") or "").strip().upper()

    where_clauses: list[str] = []
    params: list[object] = []

    if status_filter in VALID_ALERT_STATUSES:
        where_clauses.append("a.status = ?")
        params.append(status_filter)
    if risk_filter in {"MEDIUM", "HIGH"}:
        where_clauses.append("a.risk_level = ?")
        params.append(risk_filter)

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    rows = db.fetch_all(
        f"""
        SELECT
          a.id AS alert_id,
          a.transaction_id,
          t.transaction_ref,
          t.amount,
          t.currency,
          t.channel,
          t.merchant_name,
          a.prediction_id,
          p.fraud_probability_percent,
          a.risk_level,
          a.status,
          a.review_notes,
          a.reviewed_by_user_id,
          a.reviewed_at,
          a.created_at
        FROM fraud_alerts a
        JOIN transactions t ON t.id = a.transaction_id
        JOIN prediction_history p ON p.id = a.prediction_id
        {where_sql}
        ORDER BY a.id DESC
        """,
        tuple(params),
    )
    return jsonify({"items": rows, "total": len(rows)})


@api_bp.patch("/alerts/<int:alert_id>/review")
@require_auth
def review_alert(alert_id: int):
    db = current_app.extensions["db"]
    existing = db.fetch_one("SELECT id, status FROM fraud_alerts WHERE id = ?", (alert_id,))
    if existing is None:
        return jsonify({"error": "not_found", "message": f"Alert {alert_id} not found."}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "validation_error", "message": "JSON body required."}), 400

    new_status = str(data.get("status") or "").strip().upper()
    if new_status not in VALID_ALERT_STATUSES - {"OPEN"}:
        return (
            jsonify(
                {
                    "error": "validation_error",
                    "message": "Invalid status. Allowed: IN_REVIEW, APPROVED, ESCALATED, DISMISSED.",
                }
            ),
            400,
        )

    review_notes = str(data.get("review_notes") or "").strip()
    now_iso = datetime.now(timezone.utc).isoformat()
    user = g.current_user

    db.execute(
        """
        UPDATE fraud_alerts
        SET status = ?, review_notes = ?, reviewed_by_user_id = ?, reviewed_at = ?
        WHERE id = ?
        """,
        (new_status, review_notes, user["id"], now_iso, alert_id),
    )

    log_audit_event(
        action="ALERT_REVIEWED",
        actor_user_id=user["id"],
        actor_username=user["username"],
        resource_type="fraud_alerts",
        resource_id=str(alert_id),
        details={
            "previous_status": existing["status"],
            "new_status": new_status,
            "review_notes": review_notes,
        },
    )

    updated = db.fetch_one(
        "SELECT id AS alert_id, status, review_notes, reviewed_by_user_id, reviewed_at FROM fraud_alerts WHERE id = ?",
        (alert_id,),
    )
    return jsonify(updated)
