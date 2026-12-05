"""Runtime settings, read from environment variables with development-safe defaults."""
import os
import secrets


def _int_env(name, default):
    raw = os.environ.get(name)
    if raw is None or raw.strip() == '':
        return default
    return int(raw)


def _list_env(name):
    return [item.strip() for item in os.environ.get(name, '').split(',') if item.strip()]


class Settings:
    # Random per boot when unset: tokens then stop working after a restart.
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    # Relative SQLite paths are resolved by Flask-SQLAlchemy inside the instance/ folder.
    DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///tasks.db')
    DEBUG = os.environ.get('APP_DEBUG', '0') == '1'
    HOST = os.environ.get('APP_HOST', '127.0.0.1')
    PORT = _int_env('APP_PORT', 5000)
    # Empty => no cross-origin access is allowed.
    CORS_ORIGINS = _list_env('CORS_ORIGINS')
    TOKEN_MAX_AGE_SECONDS = _int_env('TOKEN_MAX_AGE_SECONDS', 8 * 60 * 60)
