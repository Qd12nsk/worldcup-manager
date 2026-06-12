"""Controlador REST para partidos del Mundial (Blueprint Flask).

Responsabilidad: recibir peticiones HTTP, delegar al servicio y devolver JSON.
No contiene lógica de negocio ni acceso directo a la BD.
"""

from flask import Blueprint, jsonify, request

from app.exceptions import NotFoundException
from app.schemas.match_schema import match_schema, matches_schema
from app.services.match_service import MatchService

match_bp = Blueprint("matches", __name__)
_service = MatchService()


# ── GET /api/v1/matches ────────────────────────────────────────────────────────

@match_bp.get("/")
def list_matches():
    """
    Listar todos los partidos del Mundial.
    ---
    tags:
      - Partidos
    summary: Retorna la lista completa de partidos almacenados en la BD.
    parameters:
      - name: stage
        in: query
        type: string
        description: "Filtrar por fase (ej: 'Group Stage', 'Final')"
        required: false
      - name: team
        in: query
        type: string
        description: Filtrar por equipo (búsqueda parcial)
        required: false
    responses:
      200:
        description: Lista de partidos.
        schema:
          type: object
          properties:
            success:
              type: boolean
            data:
              type: array
              items:
                $ref: '#/definitions/Match'
            total:
              type: integer
    """
    stage = request.args.get("stage")
    team = request.args.get("team")

    if stage:
        matches = _service.get_matches_by_stage(stage)
    elif team:
        matches = _service.get_matches_by_team(team)
    else:
        matches = _service.get_all_matches()

    return jsonify({
        "success": True,
        "data": [m.to_dict() for m in matches],
        "total": len(matches),
    }), 200


# ── GET /api/v1/matches/<id> ───────────────────────────────────────────────────

@match_bp.get("/<int:match_id>")
def get_match(match_id: int):
    """
    Obtener un partido por ID.
    ---
    tags:
      - Partidos
    parameters:
      - name: match_id
        in: path
        type: integer
        required: true
        description: ID del partido
    responses:
      200:
        description: Datos del partido.
      404:
        description: Partido no encontrado.
    """
    match = _service.get_match_by_id(match_id)
    return jsonify({"success": True, "data": match.to_dict()}), 200


# ── GET /api/v1/matches/<id>/predictions ──────────────────────────────────────

@match_bp.get("/<int:match_id>/predictions")
def get_match_predictions(match_id: int):
    """
    Obtener predicciones de un partido.
    ---
    tags:
      - Partidos
    parameters:
      - name: match_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Lista de predicciones con estadísticas del partido.
      404:
        description: Partido no encontrado.
    """
    from app.services.prediction_service import PredictionService
    pred_service = PredictionService()

    match = _service.get_match_by_id(match_id)
    predictions = pred_service.get_predictions_by_match(match_id)
    stats = pred_service.get_match_stats(match_id)

    return jsonify({
        "success": True,
        "match": match.to_dict(),
        "predictions": [p.to_dict() for p in predictions],
        "stats": stats,
    }), 200


# ── GET /api/v1/matches/stages ────────────────────────────────────────────────

@match_bp.get("/stages/list")
def list_stages():
    """
    Listar fases disponibles del torneo.
    ---
    tags:
      - Partidos
    responses:
      200:
        description: Lista de fases únicas.
    """
    matches = _service.get_all_matches()
    stages = sorted({m.stage for m in matches if m.stage})
    return jsonify({"success": True, "data": stages}), 200
