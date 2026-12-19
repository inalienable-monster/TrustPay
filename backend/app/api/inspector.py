"""QR Payment & Payment Server Inspection API endpoints."""

from __future__ import annotations

import json
from flask import current_app, g, jsonify, request

from . import api_bp
from ..services.audit_service import log_audit_event
from ..services.auth_service import require_auth
from ..services.security_inspector import (
    InspectionValidationError,
    inspect_payment_server,
    inspect_qr_payload,
)


def _persist_inspection(result: dict, target_summary: str, metadata: dict) -> int:
    db = current_app.extensions["db"]
    return db.execute(
        """
        INSERT INTO security_inspections (
          inspection_type, target_summary, safe_score, verdict, violation_count,
          violations_json, predicted_issues_json, metadata_json, created_by_user_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            result["inspection_type"],
            target_summary[:255],
            float(result["safe_score"]),
            result["verdict"],
            int(result["violation_count"]),
            json.dumps(result["violations"]),
            json.dumps(result["predicted_issues"]),
            json.dumps(metadata),
            g.current_user["id"],
        ),
    )


@api_bp.post("/inspector/qr")
@require_auth
def inspect_qr():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "validation_error", "message": "Valid JSON body required."}), 400

    try:
        result = inspect_qr_payload(payload)
    except InspectionValidationError as exc:
        return jsonify({"error": "validation_error", "message": str(exc)}), 400

    inspection_id = _persist_inspection(
        result,
        target_summary=result["qr_payload_preview"],
        metadata=result.get("parsed_fields", {}),
    )
    result["inspection_id"] = inspection_id

    log_audit_event(
        action="QR_INSPECTED",
        actor_user_id=g.current_user["id"],
        actor_username=g.current_user["username"],
        resource_type="security_inspections",
        resource_id=str(inspection_id),
        details={
            "safe_score": result["safe_score"],
            "verdict": result["verdict"],
            "violation_count": result["violation_count"],
        },
    )
    return jsonify(result), 201


@api_bp.post("/inspector/server")
@require_auth
def inspect_server():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "validation_error", "message": "Valid JSON body required."}), 400

    try:
        result = inspect_payment_server(payload)
    except InspectionValidationError as exc:
        return jsonify({"error": "validation_error", "message": str(exc)}), 400

    inspection_id = _persist_inspection(
        result,
        target_summary=result["server_url"],
        metadata=result.get("telemetry", {}),
    )
    result["inspection_id"] = inspection_id

    log_audit_event(
        action="SERVER_INSPECTED",
        actor_user_id=g.current_user["id"],
        actor_username=g.current_user["username"],
        resource_type="security_inspections",
        resource_id=str(inspection_id),
        details={
            "server_url": result["server_url"],
            "safe_score": result["safe_score"],
            "verdict": result["verdict"],
            "violation_count": result["violation_count"],
        },
    )
    return jsonify(result), 201


@api_bp.get("/inspector/history")
@require_auth
def inspection_history():
    db = current_app.extensions["db"]
    inspection_type = (request.args.get("type") or "").strip().upper()
    try:
        limit = min(max(int(request.args.get("limit", "20")), 1), 100)
    except ValueError:
        return jsonify({"error": "validation_error", "message": "Invalid limit parameter."}), 400

    where_sql = ""
    params: list[object] = []
    if inspection_type in {"QR", "SERVER"}:
        where_sql = "WHERE inspection_type = ?"
        params.append(inspection_type)

    rows = db.fetch_all(
        f"""
        SELECT
          id AS inspection_id,
          inspection_type,
          target_summary,
          safe_score,
          verdict,
          violation_count,
          violations_json,
          predicted_issues_json,
          created_at
        FROM security_inspections
        {where_sql}
        ORDER BY id DESC
        LIMIT ?
        """,
        (*params, limit),
    )

    for row in rows:
        row["violations"] = json.loads(row.pop("violations_json") or "[]")
        row["predicted_issues"] = json.loads(row.pop("predicted_issues_json") or "[]")

    summary = db.fetch_one(
        """
        SELECT
          COUNT(*) AS total_inspections,
          COALESCE(AVG(safe_score), 100.0) AS average_safe_score,
          COALESCE(SUM(violation_count), 0) AS total_violations,
          COALESCE(SUM(CASE WHEN verdict = 'UNSAFE' THEN 1 ELSE 0 END), 0) AS unsafe_count
        FROM security_inspections
        """
    )

    return jsonify(
        {
            "items": rows,
            "summary": {
                "total_inspections": int(summary["total_inspections"]) if summary else 0,
                "average_safe_score": round(float(summary["average_safe_score"]), 2) if summary else 100.0,
                "total_violations": int(summary["total_violations"]) if summary else 0,
                "unsafe_count": int(summary["unsafe_count"]) if summary else 0,
            },
        }
    )
