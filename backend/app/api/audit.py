from flask import current_app, jsonify, request

from . import api_bp
from ..services.auth_service import require_auth


@api_bp.get("/audit-logs")
@require_auth
def list_audit_logs():
    """Return recent security and operational audit log entries."""
    db = current_app.extensions["db"]
    try:
        limit = min(max(int(request.args.get("limit", "20")), 1), 100)
    except ValueError:
        limit = 20

    rows = db.fetch_all(
        """
        SELECT
          id,
          actor_username,
          action,
          resource_type,
          resource_id,
          details_json,
          ip_address,
          created_at
        FROM audit_logs
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    )
    return jsonify({"items": rows, "total": len(rows)})
