import os
from datetime import timedelta


BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration for GreenLeaf Grocers."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "greenleaf-dev-secret-key-change-in-prod")
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", os.path.join(BASE_DIR, "greenleaf.db")
    )
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    EXPIRY_ALERT_DAYS = 15
    SLOW_MOVING_DAYS = 30
    SMTP_HOST = os.environ.get("SMTP_HOST", "")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    ALERT_RECIPIENT_EMAIL = os.environ.get("ALERT_RECIPIENT_EMAIL", "owner@greenleafgrocers.local")


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key"
    DATABASE_PATH = ":memory:"
