"""Application settings read from environment variables, with development-safe defaults."""
import os
import secrets


def _flag(name, default="0"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


def _list(name):
    return [item.strip() for item in os.environ.get(name, "").split(",") if item.strip()]


class Settings:
    # Random per boot when unset: tokens issued before a restart stop working.
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = _flag("APP_DEBUG")
    HOST = os.environ.get("APP_HOST", "127.0.0.1")
    PORT = int(os.environ.get("APP_PORT", "5000"))
    ENVIRONMENT = os.environ.get("APP_ENV", "producao")
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
    CORS_ORIGINS = _list("CORS_ORIGINS")            # empty => no cross-origin access
    TOKEN_MAX_AGE_SECONDS = int(os.environ.get("TOKEN_MAX_AGE_SECONDS", str(8 * 3600)))
    ADMIN_SQL_ENABLED = _flag("ADMIN_SQL_ENABLED")  # /admin/query is disabled unless opted in
    MAX_CONTENT_LENGTH = 1024 * 1024
    # Password of the seeded admin on a NEW database. The default is the public demo password:
    # set this before the first boot of any real deployment.
    SEED_ADMIN_PASSWORD = os.environ.get("SEED_ADMIN_PASSWORD", "admin123")
