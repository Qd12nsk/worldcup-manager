"""Configuración de la aplicación por entorno."""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Configuración base compartida por todos los entornos."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-insecure-key-change-in-prod")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    FOOTBALL_API_KEY = os.environ.get("FOOTBALL_API_KEY", "")
    FOOTBALL_API_URL = os.environ.get(
        "FOOTBALL_API_URL", "https://api.football-data.org/v4"
    )
    USE_MOCK_API = os.environ.get("USE_MOCK_API", "true").lower() == "true"
    JSON_SORT_KEYS = False


def _psycopg3_url(url: str) -> str:
    """Convierte una URL postgresql:// al dialecto psycopg3 para SQLAlchemy."""
    if url and url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


class DevelopmentConfig(Config):
    """Configuración para desarrollo local."""

    DEBUG = True
    SQLALCHEMY_DATABASE_URI = _psycopg3_url(
        os.environ.get(
            "DATABASE_URL",
            "postgresql://worldcup:worldcup@localhost:5432/worldcup_db",
        )
    )


class TestingConfig(Config):
    """Configuración para pruebas unitarias con SQLite en memoria."""

    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    USE_MOCK_API = True
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    """Configuración para producción."""

    DEBUG = False
    SQLALCHEMY_DATABASE_URI = _psycopg3_url(os.environ.get("DATABASE_URL", ""))


config_map: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
