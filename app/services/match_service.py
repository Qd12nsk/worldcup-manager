"""Servicio de lógica de negocio para partidos del Mundial."""

import logging
from datetime import datetime

from app.exceptions import NotFoundException
from app.models.match import Match
from app.repositories.match_repository import MatchRepository
from app.services.world_cup_api_service import WorldCupAPIService

logger = logging.getLogger(__name__)


class MatchService:
    """Encapsula la lógica de negocio relacionada con los partidos.

    Orquesta llamadas al repositorio y al servicio de API externa.
    No conoce detalles HTTP ni de la capa de presentación.
    """

    def __init__(
        self,
        repo: MatchRepository | None = None,
        api_service: WorldCupAPIService | None = None,
    ) -> None:
        self._repo = repo or MatchRepository()
        self._api = api_service  # Se inicializa lazy para soportar contexto de pruebas

    def _get_api(self) -> WorldCupAPIService:
        if self._api is None:
            self._api = WorldCupAPIService()
        return self._api

    # ── Sincronización desde API ──────────────────────────────────────────────

    def sync_matches_from_api(self) -> dict:
        """Descarga partidos de la API/mock y los persiste en la BD.

        Solo inserta partidos nuevos (idempotente por external_id).

        Returns:
            Diccionario con estadísticas de la sincronización.
        """
        raw_matches = self._get_api().fetch_matches()
        match_objects = [self._map_to_model(m) for m in raw_matches]
        inserted = self._repo.bulk_insert_new(match_objects)
        total = self._repo.count()
        logger.info("Sync completado: %d nuevos, %d total en BD.", inserted, total)
        return {
            "success": True,
            "fetched": len(raw_matches),
            "inserted": inserted,
            "total_in_db": total,
        }

    # ── Consultas ─────────────────────────────────────────────────────────────

    def get_all_matches(self) -> list[Match]:
        """Retorna todos los partidos ordenados por fecha."""
        matches = self._repo.get_all()
        return sorted(matches, key=lambda m: (m.match_date or datetime.min))

    def get_match_by_id(self, match_id: int) -> Match:
        """Retorna un partido por ID o lanza NotFoundException.

        Args:
            match_id: Clave primaria del partido.

        Raises:
            NotFoundException: Si el partido no existe.
        """
        match = self._repo.get_by_id(match_id)
        if not match:
            raise NotFoundException(f"Partido con id={match_id} no encontrado.")
        return match

    def get_matches_by_stage(self, stage: str) -> list[Match]:
        """Retorna partidos filtrados por fase del torneo.

        Args:
            stage: Nombre de la fase (ej. 'Group Stage', 'Final').
        """
        return self._repo.get_by_stage(stage)

    def get_matches_by_team(self, team_name: str) -> list[Match]:
        """Retorna partidos donde participó el equipo indicado.

        Args:
            team_name: Nombre o parte del nombre del equipo.
        """
        return self._repo.get_by_team(team_name)

    # ── Mapeo API → Modelo ────────────────────────────────────────────────────

    @staticmethod
    def _map_to_model(data: dict) -> Match:
        """Transforma el diccionario de la API en una instancia Match."""
        match_date = None
        raw_date = data.get("match_date")
        if raw_date:
            try:
                match_date = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                match_date = match_date.replace(tzinfo=None)
            except (ValueError, AttributeError):
                logger.warning("Fecha inválida ignorada: %s", raw_date)

        return Match(
            external_id=str(data["id"]),
            home_team=data["home_team"],
            away_team=data["away_team"],
            match_date=match_date,
            stage=data.get("stage"),
            group_name=data.get("group"),
            venue=data.get("venue"),
            city=data.get("city"),
            home_score=data.get("home_score"),
            away_score=data.get("away_score"),
            status=data.get("status", "SCHEDULED"),
        )
