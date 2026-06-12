"""Capa de Acceso a Datos — Repositorios."""

from app.repositories.match_repository import MatchRepository
from app.repositories.prediction_repository import PredictionRepository

__all__ = ["MatchRepository", "PredictionRepository"]
