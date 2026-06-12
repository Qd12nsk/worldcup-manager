"""Modelo ORM para un partido del Mundial de Fútbol."""

from datetime import datetime

from app.extensions import db


class Match(db.Model):
    """Representa un partido oficial del Mundial FIFA 2022.

    Attributes:
        id: Clave primaria autoincremental.
        external_id: Identificador único proveniente de la API externa.
        home_team: Nombre del equipo local.
        away_team: Nombre del equipo visitante.
        match_date: Fecha y hora UTC del partido.
        stage: Fase del torneo (ej. 'Group Stage', 'Round of 16', 'Final').
        group_name: Nombre del grupo (A-H), None si es eliminatoria.
        venue: Nombre del estadio.
        city: Ciudad sede.
        home_score: Goles del equipo local (None si no se ha jugado).
        away_score: Goles del equipo visitante (None si no se ha jugado).
        status: Estado del partido: SCHEDULED | LIVE | FINISHED | POSTPONED.
        created_at: Timestamp de creación del registro.
        updated_at: Timestamp de última actualización.
    """

    __tablename__ = "matches"

    id = db.Column(db.Integer, primary_key=True)
    external_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    home_team = db.Column(db.String(100), nullable=False)
    away_team = db.Column(db.String(100), nullable=False)
    match_date = db.Column(db.DateTime, nullable=True)
    stage = db.Column(db.String(60), nullable=True)
    group_name = db.Column(db.String(20), nullable=True)
    venue = db.Column(db.String(150), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    home_score = db.Column(db.Integer, nullable=True)
    away_score = db.Column(db.Integer, nullable=True)
    status = db.Column(
        db.String(20), nullable=False, default="SCHEDULED", index=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Relación 1-N con predicciones
    predictions = db.relationship(
        "Prediction",
        backref="match",
        lazy="select",
        cascade="all, delete-orphan",
    )

    # ── Métodos de negocio simples ─────────────────────────────────────────────

    @property
    def predictions_count(self) -> int:
        """Número de predicciones registradas para este partido."""
        return len(self.predictions)

    @property
    def result(self) -> str | None:
        """Resultado textual si el partido finalizó, None en caso contrario."""
        if self.status != "FINISHED" or self.home_score is None:
            return None
        if self.home_score > self.away_score:
            return "home"
        if self.away_score > self.home_score:
            return "away"
        return "draw"

    def to_dict(self) -> dict:
        """Serializa el modelo a diccionario para respuestas JSON."""
        return {
            "id": self.id,
            "external_id": self.external_id,
            "home_team": self.home_team,
            "away_team": self.away_team,
            "match_date": self.match_date.isoformat() if self.match_date else None,
            "stage": self.stage,
            "group_name": self.group_name,
            "venue": self.venue,
            "city": self.city,
            "home_score": self.home_score,
            "away_score": self.away_score,
            "status": self.status,
            "result": self.result,
            "predictions_count": len(self.predictions),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Match {self.home_team} vs {self.away_team} [{self.stage}]>"
