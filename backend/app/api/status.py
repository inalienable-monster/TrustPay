from flask import jsonify

from . import api_bp


@api_bp.get("/status")
def system_status():
    """Return foundational environment and module readiness metadata."""
    return jsonify(
        {
            "phase": "Phase 1 — Project Setup & Design Foundation",
            "api_version": "v1",
            "modules": {
                "backend": "ready",
                "database": "planned_phase_2",
                "ml_engine": "planned_phase_3",
                "risk_scoring": "planned_phase_4",
            },
        }
    )
