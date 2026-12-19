from flask import Blueprint

api_bp = Blueprint("api", __name__)

from . import alerts, analytics, audit, auth, health, inspector, reports, status, transactions  # noqa: E402, F401
