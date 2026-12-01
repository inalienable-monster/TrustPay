from flask import Flask, jsonify
from flask_cors import CORS

from .api import api_bp
from .config import Config
from .db.database import DatabaseManager


def create_app(config_class: type[Config] = Config, config_overrides: dict | None = None) -> Flask:
    """Application factory for the TrustPay Flask API."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    if config_overrides:
        app.config.update(config_overrides)

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": app.config["CORS_ORIGINS"],
                "methods": ["GET", "POST", "PATCH", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"],
            }
        },
    )

    db = DatabaseManager(app.config["DATABASE_URL"])
    db.init_schema()
    db.seed_default_admin(
        username=app.config["DEFAULT_ADMIN_USERNAME"],
        email=app.config["DEFAULT_ADMIN_EMAIL"],
        password=app.config["DEFAULT_ADMIN_PASSWORD"],
    )
    app.extensions["db"] = db

    app.register_blueprint(api_bp, url_prefix="/api/v1")

    @app.errorhandler(404)
    def handle_404(_err):
        return jsonify({"error": "not_found", "message": "Resource not found."}), 404

    @app.errorhandler(405)
    def handle_405(_err):
        return jsonify({"error": "method_not_allowed", "message": "HTTP method not allowed."}), 405

    @app.errorhandler(500)
    def handle_500(_err):
        return jsonify({"error": "internal_server_error", "message": "Unexpected server error."}), 500

    return app
