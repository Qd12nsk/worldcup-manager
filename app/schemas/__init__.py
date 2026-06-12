"""Schemas de Marshmallow para serialización y validación de DTOs."""

from app.schemas.match_schema import MatchSchema
from app.schemas.prediction_schema import PredictionSchema, PredictionCreateSchema

__all__ = ["MatchSchema", "PredictionSchema", "PredictionCreateSchema"]
