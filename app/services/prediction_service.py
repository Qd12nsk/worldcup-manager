"""Servicio de lógica de negocio para predicciones de partidos."""

import logging

from app.exceptions import NotFoundException, ValidationException
from app.models.prediction import Prediction
from app.repositories.match_repository import MatchRepository
from app.repositories.prediction_repository import PredictionRepository

logger = logging.getLogger(__name__)

# Valores permitidos para el campo predicted_winner
VALID_WINNERS = ("home", "away", "draw")


class PredictionService:
    """Encapsula la lógica de negocio para registrar y consultar predicciones.

    Aplica validaciones de negocio antes de delegar al repositorio.
    """

    def __init__(
        self,
        pred_repo: PredictionRepository | None = None,
        match_repo: MatchRepository | None = None,
    ) -> None:
        self._pred_repo = pred_repo or PredictionRepository()
        self._match_repo = match_repo or MatchRepository()

    # ── Consultas ─────────────────────────────────────────────────────────────

    def get_all_predictions(self) -> list[Prediction]:
        """Retorna todas las predicciones registradas."""
        return self._pred_repo.get_all()

    def get_prediction_by_id(self, prediction_id: int) -> Prediction:
        """Retorna una predicción por ID o lanza NotFoundException."""
        pred = self._pred_repo.get_by_id(prediction_id)
        if not pred:
            raise NotFoundException(f"Predicción con id={prediction_id} no encontrada.")
        return pred

    def get_predictions_by_match(self, match_id: int) -> list[Prediction]:
        """Retorna todas las predicciones de un partido específico.

        Raises:
            NotFoundException: Si el partido no existe.
        """
        if not self._match_repo.get_by_id(match_id):
            raise NotFoundException(f"Partido con id={match_id} no encontrado.")
        return self._pred_repo.get_by_match_id(match_id)

    def get_predictions_by_user(self, user_name: str) -> list[Prediction]:
        """Retorna todas las predicciones de un usuario."""
        return self._pred_repo.get_by_user(user_name)

    def get_match_stats(self, match_id: int) -> dict:
        """Retorna estadísticas agregadas de predicciones para un partido."""
        if not self._match_repo.get_by_id(match_id):
            raise NotFoundException(f"Partido con id={match_id} no encontrado.")
        return self._pred_repo.get_stats_by_match(match_id)

    # ── Creación ──────────────────────────────────────────────────────────────

    def create_prediction(self, data: dict) -> Prediction:
        """Crea y persiste una nueva predicción.

        Aplica las siguientes reglas de negocio:
          - El partido debe existir.
          - predicted_winner debe ser 'home', 'away' o 'draw'.
          - Los marcadores predichos deben ser enteros no negativos.
          - El predicted_winner debe ser consistente con el marcador predicho.

        Args:
            data: Diccionario con los campos de la predicción.

        Returns:
            La predicción persistida.

        Raises:
            NotFoundException: Si el partido no existe.
            ValidationException: Si los datos no cumplen las reglas.
        """
        match_id = data.get("match_id")
        if not self._match_repo.get_by_id(match_id):
            raise NotFoundException(f"Partido con id={match_id} no encontrado.")

        self._validate_prediction_data(data)

        prediction = Prediction(
            match_id=match_id,
            predicted_winner=data["predicted_winner"].lower(),
            home_score_prediction=int(data["home_score_prediction"]),
            away_score_prediction=int(data["away_score_prediction"]),
            user_name=data.get("user_name"),
            notes=data.get("notes"),
        )
        return self._pred_repo.save(prediction)

    # ── Actualización ────────────────────────────────────────────────────────

    def update_prediction(self, prediction_id: int, data: dict) -> Prediction:
        """Actualiza una predicción existente.

        Args:
            prediction_id: ID de la predicción a modificar.
            data: Campos a actualizar (parcial o completo).

        Raises:
            NotFoundException: Si la predicción no existe.
            ValidationException: Si los datos actualizados son inválidos.
        """
        pred = self.get_prediction_by_id(prediction_id)
        self._validate_prediction_data(data)

        pred.predicted_winner = data.get("predicted_winner", pred.predicted_winner).lower()
        pred.home_score_prediction = int(data.get("home_score_prediction", pred.home_score_prediction))
        pred.away_score_prediction = int(data.get("away_score_prediction", pred.away_score_prediction))
        pred.user_name = data.get("user_name", pred.user_name)
        pred.notes = data.get("notes", pred.notes)
        return self._pred_repo.save(pred)

    # ── Eliminación ──────────────────────────────────────────────────────────

    def delete_prediction(self, prediction_id: int) -> None:
        """Elimina una predicción por ID.

        Raises:
            NotFoundException: Si la predicción no existe.
        """
        pred = self.get_prediction_by_id(prediction_id)
        self._pred_repo.delete(pred)

    # ── Validaciones de negocio ───────────────────────────────────────────────

    @staticmethod
    def _validate_prediction_data(data: dict) -> None:
        """Valida las reglas de negocio para una predicción.

        Raises:
            ValidationException: Con detalles de cada error encontrado.
        """
        errors: dict[str, str] = {}

        winner = str(data.get("predicted_winner", "")).lower()
        if winner not in VALID_WINNERS:
            errors["predicted_winner"] = (
                f"Debe ser uno de: {', '.join(VALID_WINNERS)}. Se recibió: '{winner}'"
            )

        try:
            home = int(data["home_score_prediction"])
            if home < 0:
                errors["home_score_prediction"] = "El marcador no puede ser negativo."
        except (TypeError, ValueError, KeyError):
            errors["home_score_prediction"] = "Debe ser un número entero no negativo."

        try:
            away = int(data["away_score_prediction"])
            if away < 0:
                errors["away_score_prediction"] = "El marcador no puede ser negativo."
        except (TypeError, ValueError, KeyError):
            errors["away_score_prediction"] = "Debe ser un número entero no negativo."

        # Consistencia ganador ↔ marcador (solo si ambos son válidos)
        if not errors:
            if winner == "home" and home <= away:
                errors["predicted_winner"] = (
                    "Si predice victoria local, el marcador local debe ser mayor."
                )
            elif winner == "away" and away <= home:
                errors["predicted_winner"] = (
                    "Si predice victoria visitante, el marcador visitante debe ser mayor."
                )
            elif winner == "draw" and home != away:
                errors["predicted_winner"] = (
                    "Si predice empate, ambos marcadores deben ser iguales."
                )

        if errors:
            raise ValidationException("Datos de predicción inválidos.", errors)
