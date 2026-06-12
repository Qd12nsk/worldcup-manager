"""Repositorio especializado para el modelo Match."""

import logging

from app.extensions import db
from app.models.match import Match
from app.repositories.base_repository import BaseRepository

logger = logging.getLogger(__name__)


class MatchRepository(BaseRepository[Match]):
    """Acceso a datos específico para partidos del Mundial.

    Hereda CRUD genérico de BaseRepository y agrega consultas propias
    del dominio de partidos de fútbol.
    """

    def __init__(self) -> None:
        super().__init__(Match)

    # ── Consultas específicas ─────────────────────────────────────────────────

    def get_by_external_id(self, external_id: str) -> Match | None:
        """Busca un partido por su ID proveniente de la API externa."""
        return Match.query.filter_by(external_id=external_id).first()

    def get_by_stage(self, stage: str) -> list[Match]:
        """Retorna todos los partidos de una fase (ej. 'Group Stage')."""
        return Match.query.filter(
            Match.stage.ilike(f"%{stage}%")
        ).order_by(Match.match_date).all()

    def get_by_team(self, team_name: str) -> list[Match]:
        """Retorna partidos en los que participó el equipo (local o visitante)."""
        pattern = f"%{team_name}%"
        return Match.query.filter(
            db.or_(
                Match.home_team.ilike(pattern),
                Match.away_team.ilike(pattern),
            )
        ).order_by(Match.match_date).all()

    def get_by_status(self, status: str) -> list[Match]:
        """Retorna partidos filtrados por estado (SCHEDULED, FINISHED, etc.)."""
        return Match.query.filter_by(status=status.upper()).order_by(Match.match_date).all()

    def bulk_insert_new(self, matches: list[Match]) -> int:
        """Inserta en bloque solo los partidos que aún no existen en BD.

        Compara por `external_id` para evitar duplicados al re-sincronizar.

        Returns:
            Cantidad de partidos nuevos insertados.
        """
        inserted = 0
        for match in matches:
            if not self.get_by_external_id(match.external_id):
                db.session.add(match)
                inserted += 1
        if inserted:
            db.session.commit()
            logger.info("Se insertaron %d nuevos partidos.", inserted)
        return inserted
