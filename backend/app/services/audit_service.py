"""Audit logging service for security and operational traceability."""

from __future__ import annotations

import json
from typing import Any

from flask import current_app, request


def log_audit_event(
    action: str,
    actor_user_id: int | None = None,
    actor_username: str | None = None,
    resource_type: str | None = None,
    resource_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    db = current_app.extensions["db"]
    ip_addr = request.remote_addr if request else None
    db.execute(
        """
        INSERT INTO audit_logs (
          actor_user_id, actor_username, action, resource_type, resource_id, details_json, ip_address
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            actor_user_id,
            actor_username,
            action,
            resource_type,
            resource_id,
            json.dumps(details) if details is not None else None,
            ip_addr,
        ),
    )
