import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Base configuration for TrustPay Flask backend."""

    SECRET_KEY = os.getenv("SECRET_KEY", "trustpay-local-dev-secret")
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"
    BACKEND_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
    BACKEND_PORT = int(os.getenv("BACKEND_PORT", "5000"))
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///trustpay.db")
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173"
        ).split(",")
        if origin.strip()
    ]
