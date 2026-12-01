import csv
import io
from flask import Response, current_app, g, jsonify, request

from . import api_bp
from ..services.audit_service import log_audit_event
from ..services.auth_service import require_auth


@api_bp.get("/reports/export")
@require_auth
def export_report():
    db = current_app.extensions["db"]
    export_format = (request.args.get("format") or "csv").strip().lower()

    rows = db.fetch_all(
        """
        SELECT
          t.transaction_ref,
          t.amount,
          t.currency,
          t.channel,
          t.merchant_name,
          p.model_name,
          p.fraud_probability_percent,
          p.predicted_label,
          p.risk_level,
          p.suggested_action,
          t.created_at
        FROM transactions t
        JOIN prediction_history p ON p.transaction_id = t.id
        ORDER BY t.id DESC
        """
    )

    user = g.current_user
    log_audit_event(
        action="REPORT_EXPORTED",
        actor_user_id=user["id"],
        actor_username=user["username"],
        resource_type="reports",
        details={"format": export_format, "row_count": len(rows)},
    )

    if export_format == "json":
        return jsonify({"count": len(rows), "items": rows})

    output = io.StringIO()
    fieldnames = [
        "transaction_ref",
        "amount",
        "currency",
        "channel",
        "merchant_name",
        "model_name",
        "fraud_probability_percent",
        "predicted_label",
        "risk_level",
        "suggested_action",
        "created_at",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=trustpay_risk_report.csv"
        },
    )
