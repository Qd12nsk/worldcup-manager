"""Pruebas unitarias para PredictionService."""

import pytest
from unittest.mock import MagicMock

from app.exceptions import NotFoundException, ValidationException
from app.models.prediction import Prediction
from app.services.prediction_service import PredictionService


class TestPredictionValidation:
    """Pruebas de las reglas de validación de predicciones."""

    def test_valid_home_win_prediction(self):
        """Predicción de victoria local válida no debe lanzar excepción."""
        data = {
            "match_id": 1,
            "predicted_winner": "home",
            "home_score_prediction": 2,
            "away_score_prediction": 0,
        }
        PredictionService._validate_prediction_data(data)  # No debe lanzar

    def test_valid_away_win_prediction(self):
        """Predicción de victoria visitante válida no debe lanzar excepción."""
        data = {
            "match_id": 1,
            "predicted_winner": "away",
            "home_score_prediction": 0,
            "away_score_prediction": 3,
        }
        PredictionService._validate_prediction_data(data)

    def test_valid_draw_prediction(self):
        """Predicción de empate válida no debe lanzar excepción."""
        data = {
            "match_id": 1,
            "predicted_winner": "draw",
            "home_score_prediction": 1,
            "away_score_prediction": 1,
        }
        PredictionService._validate_prediction_data(data)

    def test_invalid_winner_value(self):
        """predicted_winner inválido debe lanzar ValidationException."""
        data = {
            "predicted_winner": "nobody",
            "home_score_prediction": 1,
            "away_score_prediction": 0,
        }
        with pytest.raises(ValidationException) as exc_info:
            PredictionService._validate_prediction_data(data)
        assert "predicted_winner" in exc_info.value.errors

    def test_home_win_with_equal_scores(self):
        """'home' con marcadores iguales debe fallar."""
        data = {
            "predicted_winner": "home",
            "home_score_prediction": 1,
            "away_score_prediction": 1,
        }
        with pytest.raises(ValidationException):
            PredictionService._validate_prediction_data(data)

    def test_away_win_with_home_higher(self):
        """'away' con local mayor debe fallar."""
        data = {
            "predicted_winner": "away",
            "home_score_prediction": 3,
            "away_score_prediction": 1,
        }
        with pytest.raises(ValidationException):
            PredictionService._validate_prediction_data(data)

    def test_draw_with_different_scores(self):
        """'draw' con marcadores distintos debe fallar."""
        data = {
            "predicted_winner": "draw",
            "home_score_prediction": 2,
            "away_score_prediction": 1,
        }
        with pytest.raises(ValidationException):
            PredictionService._validate_prediction_data(data)

    def test_negative_score(self):
        """Marcador negativo debe lanzar ValidationException."""
        data = {
            "predicted_winner": "home",
            "home_score_prediction": -1,
            "away_score_prediction": 0,
        }
        with pytest.raises(ValidationException) as exc_info:
            PredictionService._validate_prediction_data(data)
        assert "home_score_prediction" in exc_info.value.errors

    def test_non_integer_score(self):
        """Marcador no entero debe lanzar ValidationException."""
        data = {
            "predicted_winner": "away",
            "home_score_prediction": "dos",
            "away_score_prediction": 3,
        }
        with pytest.raises(ValidationException) as exc_info:
            PredictionService._validate_prediction_data(data)
        assert "home_score_prediction" in exc_info.value.errors


class TestPredictionServiceCreate:
    """Pruebas de creación de predicciones."""

    def test_create_prediction_success(self, app):
        """create_prediction debe persistir y retornar la predicción."""
        with app.app_context():
            mock_match = MagicMock()
            mock_pred_repo = MagicMock()
            mock_match_repo = MagicMock()
            mock_match_repo.get_by_id.return_value = mock_match

            saved_pred = MagicMock(spec=Prediction)
            mock_pred_repo.save.return_value = saved_pred

            service = PredictionService(
                pred_repo=mock_pred_repo, match_repo=mock_match_repo
            )
            data = {
                "match_id": 1,
                "predicted_winner": "home",
                "home_score_prediction": 3,
                "away_score_prediction": 1,
                "user_name": "TestUser",
            }
            result = service.create_prediction(data)

            assert result == saved_pred
            mock_pred_repo.save.assert_called_once()

    def test_create_prediction_match_not_found(self, app):
        """create_prediction debe lanzar NotFoundException si el partido no existe."""
        with app.app_context():
            mock_pred_repo = MagicMock()
            mock_match_repo = MagicMock()
            mock_match_repo.get_by_id.return_value = None

            service = PredictionService(
                pred_repo=mock_pred_repo, match_repo=mock_match_repo
            )
            data = {
                "match_id": 9999,
                "predicted_winner": "home",
                "home_score_prediction": 2,
                "away_score_prediction": 0,
            }
            with pytest.raises(NotFoundException):
                service.create_prediction(data)

    def test_create_prediction_invalid_data(self, app):
        """create_prediction debe lanzar ValidationException con datos inválidos."""
        with app.app_context():
            mock_match = MagicMock()
            mock_pred_repo = MagicMock()
            mock_match_repo = MagicMock()
            mock_match_repo.get_by_id.return_value = mock_match

            service = PredictionService(
                pred_repo=mock_pred_repo, match_repo=mock_match_repo
            )
            data = {
                "match_id": 1,
                "predicted_winner": "home",
                "home_score_prediction": 0,  # home=0, away=0 → inválido para 'home'
                "away_score_prediction": 0,
            }
            with pytest.raises(ValidationException):
                service.create_prediction(data)


class TestPredictionServiceDelete:
    """Pruebas de eliminación de predicciones."""

    def test_delete_existing_prediction(self, app):
        """delete_prediction debe llamar al repositorio si la predicción existe."""
        with app.app_context():
            mock_pred = MagicMock(spec=Prediction)
            mock_pred_repo = MagicMock()
            mock_pred_repo.get_by_id.return_value = mock_pred
            mock_match_repo = MagicMock()

            service = PredictionService(
                pred_repo=mock_pred_repo, match_repo=mock_match_repo
            )
            service.delete_prediction(1)

            mock_pred_repo.delete.assert_called_once_with(mock_pred)

    def test_delete_nonexistent_prediction(self, app):
        """delete_prediction debe lanzar NotFoundException si no existe."""
        with app.app_context():
            mock_pred_repo = MagicMock()
            mock_pred_repo.get_by_id.return_value = None
            mock_match_repo = MagicMock()

            service = PredictionService(
                pred_repo=mock_pred_repo, match_repo=mock_match_repo
            )
            with pytest.raises(NotFoundException):
                service.delete_prediction(9999)


class TestPredictionModel:
    """Pruebas del modelo Prediction."""

    def test_prediction_to_dict_keys(self):
        """to_dict debe incluir todas las claves requeridas."""
        p = Prediction(
            match_id=1,
            predicted_winner="home",
            home_score_prediction=2,
            away_score_prediction=0,
        )
        d = p.to_dict()
        expected = {
            "id", "match_id", "predicted_winner",
            "home_score_prediction", "away_score_prediction",
            "user_name", "notes",
        }
        assert expected.issubset(d.keys())
