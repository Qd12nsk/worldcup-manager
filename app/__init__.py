"""Factory principal de la aplicación Flask (Application Factory Pattern)."""

import logging
import os

from flasgger import Swagger
from flask import Flask

from app.config import config_map
from app.extensions import db

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Configuración de Swagger / OpenAPI
# ──────────────────────────────────────────────────────────────────────────────
SWAGGER_CONFIG = {
    "headers": [],
    "specs": [
        {
            "endpoint": "apispec",
            "route": "/apispec.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/api/docs/",
}

SWAGGER_TEMPLATE = {
    "swagger": "2.0",
    "info": {
        "title": "World Cup Manager API",
        "description": (
            "API REST para la gestión de partidos y predicciones "
            "del Mundial de Fútbol FIFA 2022. "
            "Arquitectura de 3 capas: Presentación → Negocio → Datos."
        ),
        "version": "1.0.0",
        "contact": {"email": "admin@worldcup.dev"},
    },
    "basePath": "/api/v1",
    "schemes": ["http", "https"],
    "consumes": ["application/json"],
    "produces": ["application/json"],
    "tags": [
        {"name": "Partidos", "description": "Operaciones sobre partidos del Mundial"},
        {"name": "Predicciones", "description": "Registro y consulta de predicciones"},
        {"name": "Sistema", "description": "Estado y sincronización del sistema"},
    ],
}


# ──────────────────────────────────────────────────────────────────────────────
# Application Factory
# ──────────────────────────────────────────────────────────────────────────────
def create_app(config_name: str | None = None) -> Flask:
    """Crea y configura la instancia Flask.

    Args:
        config_name: Nombre del entorno ('development', 'testing', 'production').
                     Por defecto usa la variable de entorno FLASK_ENV.

    Returns:
        Instancia de Flask completamente configurada.
    """
    app = Flask(__name__)

    # ── Configuración ──────────────────────────────────────────────────────────
    env = config_name or os.environ.get("FLASK_ENV", "development")
    cfg_class = config_map.get(env, config_map["development"])
    app.config.from_object(cfg_class)

    # ── Logging ────────────────────────────────────────────────────────────────
    logging.basicConfig(
        level=logging.DEBUG if app.config.get("DEBUG") else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # ── Extensiones ────────────────────────────────────────────────────────────
    db.init_app(app)
    Swagger(app, config=SWAGGER_CONFIG, template=SWAGGER_TEMPLATE)

    # ── Blueprints (Capa de Presentación) ──────────────────────────────────────
    from app.controllers.match_controller import match_bp
    from app.controllers.prediction_controller import prediction_bp
    from app.controllers.system_controller import system_bp
    from app.controllers.web_controller import web_bp

    app.register_blueprint(web_bp)                                    # Páginas web
    app.register_blueprint(match_bp, url_prefix="/api/v1/matches")
    app.register_blueprint(prediction_bp, url_prefix="/api/v1/predictions")
    app.register_blueprint(system_bp, url_prefix="/api/v1/system")

    # ── Manejadores de errores ─────────────────────────────────────────────────
    from app.exceptions.handlers import register_error_handlers

    register_error_handlers(app)

    # ── Inicialización de base de datos y carga automática ─────────────────────
    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            _seed_matches(app)

    return app


def _seed_matches(app: Flask) -> None:
    """Carga inicial automática de partidos desde la API al arrancar."""
    try:
        from app.services.match_service import MatchService

        service = MatchService()
        result = service.sync_matches_from_api()
        logger.info("Carga inicial de partidos: %s", result)
    except Exception as exc:  # pylint: disable=broad-except
        logger.error("Error en carga inicial de partidos: %s", exc)
