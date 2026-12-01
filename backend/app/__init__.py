from flask import Flask
from flask_cors import CORS

from .config import Config
from .api import api_bp


def create_app(config_class: type[Config] = Config) -> Flask:
    """Application factory for the TrustPay Flask API."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
    )

    app.register_blueprint(api_bp, url_prefix="/api/v1")

    return app
