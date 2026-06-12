"""Controlador REST para predicciones de partidos (Blueprint Flask)."""

from marshmallow import ValidationError
from flask import Blueprint, jsonify, request

from app.exceptions import ValidationException
from app.services.prediction_service import PredictionService
from app.schemas.prediction_schema import (
    prediction_create_schema,
    prediction_schema,
    predictions_schema,
    prediction_update_schema,
)

prediction_bp = Blueprint("predictions", __name__)
_service = PredictionService()


# ── GET /api/v1/predictions ───────────────────────────────────────────────────

@prediction_bp.get("/")
def list_predictions():
    """
    Listar todas las predicciones.
    ---
    tags:
      - Predicciones
    summary: Retorna todas las predicciones registradas.
    parameters:
      - name: user
        in: query
        type: string
        description: Filtrar por nombre de usuario
        required: false
    responses:
      200:
        description: Lista de predicciones.
        schema:
          type: object
          properties:
            success:
              type: boolean
            data:
              type: array
            total:
              type: integer
    """
    user = request.args.get("user")
    if user:
        predictions = _service.get_predictions_by_user(user)
    else:
        predictions = _service.get_all_predictions()

    return jsonify({
        "success": True,
        "data": [p.to_dict() for p in predictions],
        "total": len(predictions),
    }), 200


# ── GET /api/v1/predictions/<id> ──────────────────────────────────────────────

@prediction_bp.get("/<int:prediction_id>")
def get_prediction(prediction_id: int):
    """
    Obtener una predicción por ID.
    ---
    tags:
      - Predicciones
    parameters:
      - name: prediction_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Datos de la predicción.
      404:
        description: Predicción no encontrada.
    """
    pred = _service.get_prediction_by_id(prediction_id)
    return jsonify({"success": True, "data": pred.to_dict()}), 200


# ── POST /api/v1/predictions ──────────────────────────────────────────────────

@prediction_bp.post("/")
def create_prediction():
    """
    Registrar una nueva predicción.
    ---
    tags:
      - Predicciones
    summary: Crea una predicción para un partido del Mundial.
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - match_id
            - predicted_winner
            - home_score_prediction
            - away_score_prediction
          properties:
            match_id:
              type: integer
              description: ID del partido a predecir
              example: 13
            predicted_winner:
              type: string
              enum: [home, away, draw]
              description: Equipo ganador predicho o empate
              example: away
            home_score_prediction:
              type: integer
              description: Marcador predicho para el equipo local
              example: 1
            away_score_prediction:
              type: integer
              description: Marcador predicho para el equipo visitante
              example: 2
            user_name:
              type: string
              description: Nombre del usuario (opcional)
              example: Juanito
            notes:
              type: string
              description: Comentario adicional (opcional)
              example: Arabia Saudita rompe rachas históricas
    responses:
      201:
        description: Predicción creada exitosamente.
      400:
        description: Datos de entrada inválidos.
      404:
        description: Partido no encontrado.
    """
    payload = request.get_json(silent=True) or {}
    try:
        data = prediction_create_schema.load(payload)
    except ValidationError as exc:
        raise ValidationException("Datos de entrada inválidos.", exc.messages)

    pred = _service.create_prediction(data)
    return jsonify({
        "success": True,
        "message": "Predicción registrada exitosamente.",
        "data": pred.to_dict(),
    }), 201


# ── PUT /api/v1/predictions/<id> ─────────────────────────────────────────────

@prediction_bp.put("/<int:prediction_id>")
def update_prediction(prediction_id: int):
    """
    Actualizar una predicción existente.
    ---
    tags:
      - Predicciones
    parameters:
      - name: prediction_id
        in: path
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            predicted_winner:
              type: string
              enum: [home, away, draw]
            home_score_prediction:
              type: integer
            away_score_prediction:
              type: integer
            user_name:
              type: string
            notes:
              type: string
    responses:
      200:
        description: Predicción actualizada.
      400:
        description: Datos inválidos.
      404:
        description: Predicción no encontrada.
    """
    payload = request.get_json(silent=True) or {}
    try:
        data = prediction_update_schema.load(payload)
    except ValidationError as exc:
        raise ValidationException("Datos de actualización inválidos.", exc.messages)

    pred = _service.update_prediction(prediction_id, data)
    return jsonify({
        "success": True,
        "message": "Predicción actualizada exitosamente.",
        "data": pred.to_dict(),
    }), 200


# ── DELETE /api/v1/predictions/<id> ──────────────────────────────────────────

@prediction_bp.delete("/<int:prediction_id>")
def delete_prediction(prediction_id: int):
    """
    Eliminar una predicción.
    ---
    tags:
      - Predicciones
    parameters:
      - name: prediction_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Predicción eliminada.
      404:
        description: Predicción no encontrada.
    """
    _service.delete_prediction(prediction_id)
    return jsonify({
        "success": True,
        "message": f"Predicción {prediction_id} eliminada.",
    }), 200
