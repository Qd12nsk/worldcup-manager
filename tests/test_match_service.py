"""Pruebas unitarias para MatchService."""

import pytest
from unittest.mock import MagicMock, patch

from app.exceptions import NotFoundException
from app.models.match import Match
from app.services.match_service import MatchService


class TestMatchServiceSync:
    """Pruebas de sincronización con la API externa."""

    def test_sync_inserts_new_matches(self, app):
        """sync_matches_from_api debe insertar partidos nuevos."""
        with app.app_context():
            mock_api = MagicMock()
            mock_api.fetch_matches.return_value = [
                {
                    "id": "SYNC_001",
                    "home_team": "Brazil",
                    "away_team": "Germany",
                    "match_date": "2022-11-24T20:00:00",
                    "stage": "Group Stage",
                    "group": "G",
                    "venue": "Lusail Stadium",
                    "city": "Lusail",
                    "home_score": 2,
                    "away_score": 0,
                    "status": "FINISHED",
                }
            ]
            mock_repo = MagicMock()
            mock_repo.bulk_insert_new.return_value = 1
            mock_repo.count.return_value = 1

            service = MatchService(repo=mock_repo, api_service=mock_api)
            result = service.sync_matches_from_api()

            assert result["success"] is True
            assert result["inserted"] == 1
            assert result["fetched"] == 1
            mock_repo.bulk_insert_new.assert_called_once()

    def test_sync_skips_existing_matches(self, app):
        """sync_matches_from_api reporta 0 insertados cuando todos ya existen."""
        with app.app_context():
            mock_api = MagicMock()
            mock_api.fetch_matches.return_value = [
                {
                    "id": "WC22_001", "home_team": "Qatar", "away_team": "Ecuador",
                    "match_date": None, "stage": "Group Stage", "group": "A",
                    "venue": "", "city": "", "home_score": 0, "away_score": 2,
                    "status": "FINISHED",
                }
            ]
            mock_repo = MagicMock()
            mock_repo.bulk_insert_new.return_value = 0
            mock_repo.count.return_value = 5

            service = MatchService(repo=mock_repo, api_service=mock_api)
            result = service.sync_matches_from_api()

            assert result["inserted"] == 0
            assert result["total_in_db"] == 5

    def test_sync_returns_correct_structure(self, app):
        """El resultado de sync debe tener las claves esperadas."""
        with app.app_context():
            mock_api = MagicMock()
            mock_api.fetch_matches.return_value = []
            mock_repo = MagicMock()
            mock_repo.bulk_insert_new.return_value = 0
            mock_repo.count.return_value = 0

            service = MatchService(repo=mock_repo, api_service=mock_api)
            result = service.sync_matches_from_api()

            assert "success" in result
            assert "fetched" in result
            assert "inserted" in result
            assert "total_in_db" in result


class TestMatchServiceGet:
    """Pruebas de consulta de partidos."""

    def test_get_match_by_id_found(self, app):
        """get_match_by_id debe retornar el partido si existe."""
        with app.app_context():
            mock_match = MagicMock(spec=Match)
            mock_repo = MagicMock()
            mock_repo.get_by_id.return_value = mock_match

            service = MatchService(repo=mock_repo)
            result = service.get_match_by_id(1)

            assert result == mock_match
            mock_repo.get_by_id.assert_called_once_with(1)

    def test_get_match_by_id_not_found(self, app):
        """get_match_by_id debe lanzar NotFoundException si no existe."""
        with app.app_context():
            mock_repo = MagicMock()
            mock_repo.get_by_id.return_value = None

            service = MatchService(repo=mock_repo)
            with pytest.raises(NotFoundException) as exc_info:
                service.get_match_by_id(999)

            assert "999" in str(exc_info.value.message)

    def test_get_all_matches_sorted_by_date(self, app):
        """get_all_matches debe retornar los partidos ordenados por fecha."""
        from datetime import datetime
        with app.app_context():
            m1 = MagicMock(spec=Match)
            m1.match_date = datetime(2022, 11, 25)
            m2 = MagicMock(spec=Match)
            m2.match_date = datetime(2022, 11, 20)
            m3 = MagicMock(spec=Match)
            m3.match_date = None

            mock_repo = MagicMock()
            mock_repo.get_all.return_value = [m1, m2, m3]

            service = MatchService(repo=mock_repo)
            result = service.get_all_matches()

            # m3 (None) va primero (datetime.min), luego m2, luego m1
            assert result[1] == m2
            assert result[2] == m1

    def test_get_matches_by_stage(self, app):
        """get_matches_by_stage debe delegar al repositorio correctamente."""
        with app.app_context():
            mock_repo = MagicMock()
            mock_repo.get_by_stage.return_value = []

            service = MatchService(repo=mock_repo)
            service.get_matches_by_stage("Group Stage")

            mock_repo.get_by_stage.assert_called_once_with("Group Stage")

    def test_get_matches_by_team(self, app):
        """get_matches_by_team debe delegar al repositorio correctamente."""
        with app.app_context():
            mock_repo = MagicMock()
            mock_repo.get_by_team.return_value = []

            service = MatchService(repo=mock_repo)
            service.get_matches_by_team("Argentina")

            mock_repo.get_by_team.assert_called_once_with("Argentina")


class TestMatchModel:
    """Pruebas del modelo Match."""

    def test_match_result_home_win(self):
        """result debe ser 'home' si el local ganó."""
        m = Match(home_score=2, away_score=0, status="FINISHED")
        assert m.result == "home"

    def test_match_result_away_win(self):
        """result debe ser 'away' si el visitante ganó."""
        m = Match(home_score=0, away_score=3, status="FINISHED")
        assert m.result == "away"

    def test_match_result_draw(self):
        """result debe ser 'draw' si empató."""
        m = Match(home_score=1, away_score=1, status="FINISHED")
        assert m.result == "draw"

    def test_match_result_none_if_not_finished(self):
        """result debe ser None si el partido no terminó."""
        m = Match(home_score=None, away_score=None, status="SCHEDULED")
        assert m.result is None

    def test_match_to_dict_keys(self):
        """to_dict debe incluir todas las claves requeridas."""
        m = Match(
            external_id="X1", home_team="A", away_team="B",
            stage="Final", status="SCHEDULED",
        )
        d = m.to_dict()
        expected_keys = {
            "id", "external_id", "home_team", "away_team", "match_date",
            "stage", "group_name", "venue", "city", "home_score", "away_score",
            "status", "result", "predictions_count",
        }
        assert expected_keys.issubset(d.keys())


class TestMatchServiceMap:
    """Pruebas del mapeo API → Modelo."""

    def test_map_to_model_valid_data(self, app):
        """_map_to_model debe crear un Match válido desde datos de la API."""
        with app.app_context():
            data = {
                "id": "API_001",
                "home_team": "Spain",
                "away_team": "Costa Rica",
                "match_date": "2022-11-23T17:00:00",
                "stage": "Group Stage",
                "group": "E",
                "venue": "Al Thumama Stadium",
                "city": "Doha",
                "home_score": 7,
                "away_score": 0,
                "status": "FINISHED",
            }
            match = MatchService._map_to_model(data)
            assert match.external_id == "API_001"
            assert match.home_team == "Spain"
            assert match.home_score == 7
            assert match.match_date is not None

    def test_map_to_model_handles_invalid_date(self, app):
        """_map_to_model debe manejar fechas inválidas sin lanzar excepción."""
        with app.app_context():
            data = {
                "id": "API_002",
                "home_team": "A", "away_team": "B",
                "match_date": "fecha-invalida",
                "stage": None, "group": None, "venue": None, "city": None,
                "home_score": None, "away_score": None, "status": "SCHEDULED",
            }
            match = MatchService._map_to_model(data)
            assert match.match_date is None
