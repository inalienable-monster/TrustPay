from flask import current_app, jsonify

from . import api_bp


@api_bp.get("/status")
def system_status():
    """Return environment, database dialect, and ML module readiness."""
    db = current_app.extensions["db"]
    return jsonify(
        {
            "phase": "Phase 6 — Backend and Database Development",
            "api_version": "v1",
            "database_dialect": db.cfg.dialect,
            "modules": {
                "backend": "ready",
                "database": "ready",
                "ml_engine": "ready",
                "risk_scoring": "ready",
            },
        }
    )
