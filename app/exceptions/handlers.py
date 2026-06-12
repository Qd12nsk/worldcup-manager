"""Registro centralizado de manejadores de errores HTTP."""

import logging

from flask import Flask, jsonify

from app.exceptions import AppException, ValidationException

logger = logging.getLogger(__name__)


def register_error_handlers(app: Flask) -> None:
    """Registra todos los manejadores de error en la instancia Flask."""

    @app.errorhandler(AppException)
    def handle_app_exception(exc: AppException):
        """Captura todas las excepciones de la aplicación."""
        logger.warning("AppException [%s]: %s", exc.status_code, exc.message)
        body = {"success": False, "error": exc.message, "status_code": exc.status_code}
        if isinstance(exc, ValidationException) and exc.errors:
            body["errors"] = exc.errors
        return jsonify(body), exc.status_code

    @app.errorhandler(400)
    def handle_400(_):
        return jsonify({"success": False, "error": "Solicitud inválida", "status_code": 400}), 400

    @app.errorhandler(404)
    def handle_404(_):
        return jsonify({"success": False, "error": "Recurso no encontrado", "status_code": 404}), 404

    @app.errorhandler(405)
    def handle_405(_):
        return jsonify({"success": False, "error": "Método no permitido", "status_code": 405}), 405

    @app.errorhandler(500)
    def handle_500(exc):
        logger.error("Error interno: %s", exc)
        return jsonify({"success": False, "error": "Error interno del servidor", "status_code": 500}), 500
