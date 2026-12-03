"""Authentication, password verification, and token revocation service."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable

from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash


def _get_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="trustpay-auth-v1")


def issue_access_token(user: dict[str, Any]) -> str:
    serializer = _get_serializer()
    payload = {
        "sub": user["id"],
        "username": user["username"],
        "role": user["role"],
        "jti": uuid.uuid4().hex,
    }
    return serializer.dumps(payload)


def verify_access_token(token: str) -> dict[str, Any] | None:
    serializer = _get_serializer()
    max_age = int(current_app.config["TOKEN_EXPIRATION_SECONDS"])
    try:
        data = serializer.loads(token, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None

    db = current_app.extensions["db"]
    revoked = db.fetch_one(
        "SELECT id FROM revoked_tokens WHERE jti = ?", (data.get("jti", ""),)
    )
    if revoked is not None:
        return None

    user = db.fetch_one(
        "SELECT id, username, email, role, is_active FROM admin_users WHERE id = ?",
        (data.get("sub"),),
    )
    if user is None or not user["is_active"]:
        return None

    return {**user, "jti": data["jti"]}


def authenticate_user(username: str, password: str) -> dict[str, Any] | None:
    db = current_app.extensions["db"]
    user = db.fetch_one(
        """
        SELECT id, username, email, password_hash, role, is_active
        FROM admin_users
        WHERE username = ? OR email = ?
        """,
        (username, username),
    )
    if user is None or not user["is_active"]:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None

    now_iso = datetime.now(timezone.utc).isoformat()
    db.execute(
        "UPDATE admin_users SET last_login_at = ? WHERE id = ?",
        (now_iso, user["id"]),
    )
    return {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "role": user["role"],
    }


def revoke_token(jti: str) -> None:
    db = current_app.extensions["db"]
    existing = db.fetch_one("SELECT id FROM revoked_tokens WHERE jti = ?", (jti,))
    if existing is None:
        db.execute("INSERT INTO revoked_tokens (jti) VALUES (?)", (jti,))


def require_auth(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "unauthorized", "message": "Missing Bearer token."}), 401
        token = auth_header[len("Bearer ") :].strip()
        user = verify_access_token(token)
        if user is None:
            return jsonify({"error": "unauthorized", "message": "Invalid, expired, or revoked token."}), 401
        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper
