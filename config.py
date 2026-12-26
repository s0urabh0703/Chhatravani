
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL


# Project root directory
BASE_DIR = Path(__file__).resolve().parent


# Load private environment variables
load_dotenv(
    dotenv_path=BASE_DIR / ".env",
    override=False,
    interpolate=False
)


def get_required_env(name):
    """Return a required environment variable."""

    value = os.environ.get(name)

    if value is None or not value.strip():
        raise RuntimeError(
            f"Required environment variable is missing: {name}"
        )

    return value


class Config:

    # ==========================================
    # APPLICATION SECURITY
    # ==========================================

    SECRET_KEY = get_required_env("SECRET_KEY")

    # ==========================================
    # MYSQL DATABASE CONFIGURATION
    # ==========================================

    SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="mysql+mysqlconnector",
        username=get_required_env("DB_USER"),
        password=get_required_env("DB_PASSWORD"),
        host=get_required_env("DB_HOST"),
        port=int(get_required_env("DB_PORT")),
        database=get_required_env("DB_NAME")
    )

    STORAGE_BACKEND = os.environ.get('STORAGE_BACKEND', 'local')
    if STORAGE_BACKEND not in ('local', 'supabase'):
        raise RuntimeError('Invalid STORAGE_BACKEND')
    if STORAGE_BACKEND == 'supabase':
        SUPABASE_URL = get_required_env('SUPABASE_URL').rstrip('/')
        SUPABASE_SECRET_KEY = get_required_env('SUPABASE_SECRET_KEY')

    DB_TLS = os.environ.get("DB_TLS", "false").lower() == "true"

    if DB_TLS:
        DB_SSL_CA = Path(get_required_env("DB_SSL_CA")).resolve()

        if not DB_SSL_CA.is_file():
            raise RuntimeError("Database CA certificate missing")

        SQLALCHEMY_ENGINE_OPTIONS = {
            "pool_pre_ping": True,
            "pool_recycle": 300,
            "pool_size": 5,
            "max_overflow": 2,
            "connect_args": {
                "ssl_ca": str(DB_SSL_CA),
                "ssl_disabled": False,
                "ssl_verify_cert": True,
                "ssl_verify_identity": True,
                "tls_versions": ["TLSv1.2", "TLSv1.3"],
                "connection_timeout": 15
            }
        }

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ==========================================
    # SESSION COOKIE SECURITY
    # ==========================================

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = (
        os.environ.get("COOKIE_SECURE", "false").lower()
        == "true"
    )

    # ==========================================
    # REMEMBER COOKIE SECURITY
    # ==========================================

    REMEMBER_COOKIE_HTTPONLY = True

    REMEMBER_COOKIE_SAMESITE = "Lax"

    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE

    # ==========================================
    # FLASK-LOGIN SESSION PROTECTION
    # ==========================================

    SESSION_PROTECTION = "strong"

    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
    MAX_FORM_MEMORY_SIZE = 256 * 1024
    MAX_FORM_PARTS = 100
