"""
Application configuration.

Centralises all runtime settings (secret key, database path, etc.) and
loads values from environment variables when present, falling back to
sensible defaults for local development.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Base configuration class.

    Demonstrates encapsulation: configuration values are exposed as
    class attributes and can be overridden by subclasses or env vars.
    """
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me-in-production")
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH",
        str(BASE_DIR / "instance" / "expense_tracker.db"),
    )
    DEBUG = os.environ.get("FLASK_DEBUG", "1") == "1"

    # Session settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class ProductionConfig(Config):
    """Settings used when deployed to Render / Railway."""
    DEBUG = False
    SESSION_COOKIE_SECURE = True


def get_config():
    """Return the appropriate config class based on FLASK_ENV."""
    env = os.environ.get("FLASK_ENV", "development").lower()
    return ProductionConfig if env == "production" else Config
