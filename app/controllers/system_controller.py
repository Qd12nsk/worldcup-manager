"""Controlador REST para operaciones del sistema (health, sincronización)."""

from flask import Blueprint, jsonify

from app.services.match_service import MatchService

system_bp = Blueprint("system", __name__)


@system_bp.get("/health")
def health_check():
    """
    Verificar el estado del sistema.
    ---
    tags:
      - Sistema
    responses:
      200:
        description: Servicio operativo.
        schema:
          type: object
          properties:
            success:
              type: boolean
            status:
              type: string
              example: ok
            message:
              type: string
    """
    from app.extensions import db
    try:
        db.session.execute(db.text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "error"

    return jsonify({
        "success": True,
        "status": "ok",
        "database": db_status,
        "message": "World Cup Manager API operativa.",
    }), 200


@system_bp.post("/sync")
def sync_matches():
    """
    Sincronizar partidos desde la API externa.
    ---
    tags:
      - Sistema
    summary: Dispara la carga de partidos desde la API (o mock) y los persiste.
    responses:
      200:
        description: Resultado de la sincronización.
        schema:
          type: object
          properties:
            success:
              type: boolean
            fetched:
              type: integer
              description: Partidos obtenidos de la API
            inserted:
              type: integer
              description: Partidos nuevos insertados en BD
            total_in_db:
              type: integer
              description: Total de partidos en la BD tras la sincronización
    """
    result = MatchService().sync_matches_from_api()
    return jsonify(result), 200
