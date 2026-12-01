from flask import Blueprint

api_bp = Blueprint("api", __name__)

from . import alerts, analytics, auth, health, reports, status, transactions  # noqa: E402, F401
