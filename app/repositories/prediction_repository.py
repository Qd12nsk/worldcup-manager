"""Repositorio especializado para el modelo Prediction."""

import logging

from app.models.prediction import Prediction
from app.repositories.base_repository import BaseRepository

logger = logging.getLogger(__name__)


class PredictionRepository(BaseRepository[Prediction]):
    """Acceso a datos específico para predicciones de partidos."""

    def __init__(self) -> None:
        super().__init__(Prediction)

    # ── Consultas específicas ─────────────────────────────────────────────────

    def get_by_match_id(self, match_id: int) -> list[Prediction]:
        """Retorna todas las predicciones asociadas a un partido."""
        return (
            Prediction.query
            .filter_by(match_id=match_id)
            .order_by(Prediction.created_at.desc())
            .all()
        )

    def get_by_user(self, user_name: str) -> list[Prediction]:
        """Retorna todas las predicciones de un usuario específico."""
        return (
            Prediction.query
            .filter(Prediction.user_name.ilike(user_name))
            .order_by(Prediction.created_at.desc())
            .all()
        )

    def get_by_match_and_user(self, match_id: int, user_name: str) -> Prediction | None:
        """Retorna la predicción de un usuario para un partido concreto."""
        return Prediction.query.filter_by(
            match_id=match_id, user_name=user_name
        ).first()

    def get_stats_by_match(self, match_id: int) -> dict:
        """Calcula estadísticas agregadas de predicciones para un partido."""
        predictions = self.get_by_match_id(match_id)
        total = len(predictions)
        if total == 0:
            return {"total": 0, "home_wins": 0, "away_wins": 0, "draws": 0}
        home_wins = sum(1 for p in predictions if p.predicted_winner == "home")
        away_wins = sum(1 for p in predictions if p.predicted_winner == "away")
        draws = sum(1 for p in predictions if p.predicted_winner == "draw")
        return {
            "total": total,
            "home_wins": home_wins,
            "away_wins": away_wins,
            "draws": draws,
            "home_pct": round(home_wins / total * 100, 1),
            "away_pct": round(away_wins / total * 100, 1),
            "draw_pct": round(draws / total * 100, 1),
        }
