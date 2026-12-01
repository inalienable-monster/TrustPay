from datetime import datetime, timezone
from flask import jsonify

from . import api_bp


@api_bp.get("/health")
def health_check():
    """Return service liveness status."""
    return jsonify(
        {
            "status": "ok",
            "service": "trustpay-backend",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
