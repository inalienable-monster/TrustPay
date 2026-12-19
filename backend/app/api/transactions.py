import json
from flask import current_app, g, jsonify, request

from . import api_bp
from ..services.audit_service import log_audit_event
from ..services.auth_service import require_auth
from ..services.risk_service import (
    SensitiveDataError,
    TransactionValidationError,
    score_and_persist_transaction,
)


@api_bp.post("/transactions/predict")
@require_auth
def predict_transaction():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "validation_error", "message": "Valid JSON body required."}), 400

    try:
        result = score_and_persist_transaction(payload, user=g.current_user)
    except SensitiveDataError as exc:
        return jsonify({"error": "sensitive_data_rejected", "message": str(exc)}), 400
    except TransactionValidationError as exc:
        return (
            jsonify(
                {
                    "error": "validation_error",
                    "message": "Transaction validation failed.",
                    "details": exc.errors,
                }
            ),
            400,
        )

    log_audit_event(
        action="TRANSACTION_SCORED",
        actor_user_id=g.current_user["id"],
        actor_username=g.current_user["username"],
        resource_type="transactions",
        resource_id=str(result["transaction_id"]),
        details={
            "transaction_ref": result["transaction_ref"],
            "risk_level": result["risk_level"],
            "fraud_probability_percent": result["fraud_probability_percent"],
        },
    )
    return jsonify(result), 201


@api_bp.get("/transactions")
@require_auth
def list_transactions():
    db = current_app.extensions["db"]
    risk_level = (request.args.get("risk_level") or "").strip().upper()
    search = (request.args.get("search") or "").strip()
    start_date = (request.args.get("start_date") or "").strip()
    end_date = (request.args.get("end_date") or "").strip()
    try:
        limit = min(max(int(request.args.get("limit", "25")), 1), 100)
        offset = max(int(request.args.get("offset", "0")), 0)
    except ValueError:
        return jsonify({"error": "validation_error", "message": "Invalid pagination parameters."}), 400

    where_clauses: list[str] = []
    params: list[object] = []

    if risk_level in {"LOW", "MEDIUM", "HIGH"}:
        where_clauses.append("p.risk_level = ?")
        params.append(risk_level)

    if search:
        where_clauses.append("(t.transaction_ref LIKE ? OR t.merchant_name LIKE ?)")
        like_val = f"%{search}%"
        params.extend([like_val, like_val])

    if start_date:
        where_clauses.append("SUBSTR(t.created_at, 1, 10) >= ?")
        params.append(start_date[:10])

    if end_date:
        where_clauses.append("SUBSTR(t.created_at, 1, 10) <= ?")
        params.append(end_date[:10])

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    rows = db.fetch_all(
        f"""
        SELECT
          t.id AS transaction_id,
          t.transaction_ref,
          t.time_seconds,
          t.amount,
          t.currency,
          t.channel,
          t.merchant_name,
          t.created_at,
          p.id AS prediction_id,
          p.model_name,
          p.fraud_probability,
          p.fraud_probability_percent,
          p.predicted_class,
          p.predicted_label,
          p.risk_level,
          p.suggested_action,
          p.auto_decline_enabled
        FROM transactions t
        JOIN prediction_history p ON p.transaction_id = t.id
        {where_sql}
        ORDER BY t.id DESC
        LIMIT ? OFFSET ?
        """,
        (*params, limit, offset),
    )

    total_row = db.fetch_one(
        f"""
        SELECT COUNT(*) AS total
        FROM transactions t
        JOIN prediction_history p ON p.transaction_id = t.id
        {where_sql}
        """,
        tuple(params),
    )

    for row in rows:
        prob_pct = float(row.get("fraud_probability_percent") or 0.0)
        row["safe_payment_score"] = round(max(0.0, min(100.0, 100.0 - prob_pct)), 2)

    return jsonify(
        {
            "items": rows,
            "total": int(total_row["total"]) if total_row else 0,
            "limit": limit,
            "offset": offset,
        }
    )


@api_bp.get("/transactions/<int:tx_id>")
@require_auth
def get_transaction_detail(tx_id: int):
    db = current_app.extensions["db"]
    row = db.fetch_one(
        """
        SELECT
          t.id AS transaction_id,
          t.transaction_ref,
          t.time_seconds,
          t.amount,
          t.currency,
          t.channel,
          t.merchant_name,
          t.features_json,
          t.created_at,
          p.id AS prediction_id,
          p.model_name,
          p.fraud_probability,
          p.fraud_probability_percent,
          p.predicted_class,
          p.predicted_label,
          p.decision_threshold,
          p.risk_level,
          p.suggested_action,
          p.auto_decline_enabled,
          p.limitations_json
        FROM transactions t
        JOIN prediction_history p ON p.transaction_id = t.id
        WHERE t.id = ?
        """,
        (tx_id,),
    )
    if row is None:
        return jsonify({"error": "not_found", "message": f"Transaction {tx_id} not found."}), 404

    row["features"] = json.loads(row.pop("features_json"))
    row["limitations"] = json.loads(row.pop("limitations_json"))
    prob_pct = float(row.get("fraud_probability_percent") or 0.0)
    row["safe_payment_score"] = round(max(0.0, min(100.0, 100.0 - prob_pct)), 2)
    return jsonify(row)
