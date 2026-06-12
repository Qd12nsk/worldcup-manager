"""Pruebas de integración para los endpoints REST de la API."""

import json
import pytest
from unittest.mock import patch, MagicMock

from app.models.match import Match
from app.models.prediction import Prediction


class TestMatchEndpoints:
    """Pruebas de los endpoints de partidos."""

    def test_list_matches_returns_200(self, client, app):
        """GET /api/v1/matches/ debe retornar 200."""
        with app.app_context():
            response = client.get("/api/v1/matches/")
            assert response.status_code == 200
            data = response.get_json()
            assert data["success"] is True
            assert "data" in data
            assert "total" in data

    def test_get_match_not_found_returns_404(self, client):
        """GET /api/v1/matches/99999 debe retornar 404."""
        response = client.get("/api/v1/matches/99999")
        assert response.status_code == 404
        data = response.get_json()
        assert data["success"] is False

    def test_list_stages_returns_200(self, client):
        """GET /api/v1/matches/stages/list debe retornar 200."""
        response = client.get("/api/v1/matches/stages/list")
        assert response.status_code == 200

    def test_get_match_by_id(self, client, sample_match, app):
        """GET /api/v1/matches/<id> debe retornar el partido correcto."""
        with app.app_context():
            response = client.get(f"/api/v1/matches/{sample_match.id}")
            assert response.status_code == 200
            data = response.get_json()
            assert data["data"]["home_team"] == "Argentina"
            assert data["data"]["away_team"] == "France"

    def test_filter_by_stage(self, client):
        """GET /api/v1/matches/?stage=Final debe filtrar por fase."""
        response = client.get("/api/v1/matches/?stage=Final")
        assert response.status_code == 200


class TestPredictionEndpoints:
    """Pruebas de los endpoints de predicciones."""

    def test_list_predictions_returns_200(self, client):
        """GET /api/v1/predictions/ debe retornar 200."""
        response = client.get("/api/v1/predictions/")
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True

    def test_create_prediction_success(self, client, sample_match, app):
        """POST /api/v1/predictions/ debe crear la predicción y retornar 201."""
        with app.app_context():
            payload = {
                "match_id": sample_match.id,
                "predicted_winner": "draw",
                "home_score_prediction": 1,
                "away_score_prediction": 1,
                "user_name": "APITestUser",
                "notes": "Espero un empate en la final",
            }
            response = client.post(
                "/api/v1/predictions/",
                data=json.dumps(payload),
                content_type="application/json",
            )
            assert response.status_code == 201
            data = response.get_json()
            assert data["success"] is True
            assert data["data"]["predicted_winner"] == "draw"
            assert data["data"]["user_name"] == "APITestUser"

    def test_create_prediction_invalid_winner(self, client, sample_match, app):
        """POST con predicted_winner inválido debe retornar 400."""
        with app.app_context():
            payload = {
                "match_id": sample_match.id,
                "predicted_winner": "nobody",
                "home_score_prediction": 1,
                "away_score_prediction": 0,
            }
            response = client.post(
                "/api/v1/predictions/",
                data=json.dumps(payload),
                content_type="application/json",
            )
            assert response.status_code == 400

    def test_create_prediction_inconsistent_scores(self, client, sample_match, app):
        """POST con marcadores inconsistentes con el ganador debe retornar 400."""
        with app.app_context():
            payload = {
                "match_id": sample_match.id,
                "predicted_winner": "home",
                "home_score_prediction": 0,  # local no puede ganar con 0-1
                "away_score_prediction": 1,
            }
            response = client.post(
                "/api/v1/predictions/",
                data=json.dumps(payload),
                content_type="application/json",
            )
            assert response.status_code == 400

    def test_create_prediction_nonexistent_match(self, client):
        """POST con match_id inexistente debe retornar 404."""
        payload = {
            "match_id": 99999,
            "predicted_winner": "home",
            "home_score_prediction": 2,
            "away_score_prediction": 0,
        }
        response = client.post(
            "/api/v1/predictions/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        assert response.status_code == 404

    def test_get_prediction_not_found(self, client):
        """GET /api/v1/predictions/99999 debe retornar 404."""
        response = client.get("/api/v1/predictions/99999")
        assert response.status_code == 404

    def test_delete_prediction(self, client, sample_prediction, app):
        """DELETE /api/v1/predictions/<id> debe retornar 200."""
        with app.app_context():
            response = client.delete(f"/api/v1/predictions/{sample_prediction.id}")
            assert response.status_code == 200
            data = response.get_json()
            assert data["success"] is True


class TestSystemEndpoints:
    """Pruebas de los endpoints del sistema."""

    def test_health_check_returns_200(self, client):
        """GET /api/v1/system/health debe retornar 200."""
        response = client.get("/api/v1/system/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert data["status"] == "ok"

    def test_sync_endpoint_returns_200(self, client):
        """POST /api/v1/system/sync debe retornar 200."""
        response = client.post("/api/v1/system/sync")
        assert response.status_code == 200
        data = response.get_json()
        assert "fetched" in data
        assert "inserted" in data
