from flask import g, jsonify, request

from . import api_bp
from ..services.audit_service import log_audit_event
from ..services.auth_service import (
    authenticate_user,
    issue_access_token,
    require_auth,
    revoke_token,
)


@api_bp.post("/auth/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "validation_error", "message": "JSON body required."}), 400

    username = str(data.get("username") or "").strip()
    password = str(data.get("password") or "")
    if not username or not password:
        return (
            jsonify(
                {
                    "error": "validation_error",
                    "message": "Both 'username' and 'password' are required.",
                }
            ),
            400,
        )

    user = authenticate_user(username, password)
    if user is None:
        log_audit_event(
            action="LOGIN_FAILED",
            actor_username=username,
            resource_type="admin_users",
        )
        return jsonify({"error": "unauthorized", "message": "Invalid credentials."}), 401

    token = issue_access_token(user)
    log_audit_event(
        action="LOGIN_SUCCESS",
        actor_user_id=user["id"],
        actor_username=user["username"],
        resource_type="admin_users",
        resource_id=str(user["id"]),
    )
    return jsonify({"access_token": token, "token_type": "Bearer", "user": user})


@api_bp.post("/auth/logout")
@require_auth
def logout():
    user = g.current_user
    revoke_token(user["jti"])
    log_audit_event(
        action="LOGOUT",
        actor_user_id=user["id"],
        actor_username=user["username"],
        resource_type="revoked_tokens",
        resource_id=user["jti"],
    )
    return jsonify({"status": "logged_out"})


@api_bp.get("/auth/me")
@require_auth
def current_user_profile():
    user = g.current_user
    return jsonify(
        {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"],
        }
    )
