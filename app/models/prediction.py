"""Modelo ORM para una predicción de partido."""

from datetime import datetime

from app.extensions import db


class Prediction(db.Model):
    """Representa la predicción de un usuario sobre el resultado de un partido.

    Attributes:
        id: Clave primaria autoincremental.
        match_id: FK al partido asociado.
        predicted_winner: Resultado predicho: 'home' | 'away' | 'draw'.
        home_score_prediction: Marcador predicho para el equipo local.
        away_score_prediction: Marcador predicho para el equipo visitante.
        user_name: Nombre del usuario que realiza la predicción (opcional).
        notes: Comentario adicional del usuario (opcional).
        created_at: Timestamp de creación.
        updated_at: Timestamp de última modificación.
    """

    __tablename__ = "predictions"

    VALID_WINNERS = ("home", "away", "draw")

    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(
        db.Integer,
        db.ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    predicted_winner = db.Column(db.String(10), nullable=False)
    home_score_prediction = db.Column(db.Integer, nullable=False)
    away_score_prediction = db.Column(db.Integer, nullable=False)
    user_name = db.Column(db.String(100), nullable=True, index=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    def to_dict(self) -> dict:
        """Serializa el modelo a diccionario para respuestas JSON."""
        return {
            "id": self.id,
            "match_id": self.match_id,
            "predicted_winner": self.predicted_winner,
            "home_score_prediction": self.home_score_prediction,
            "away_score_prediction": self.away_score_prediction,
            "user_name": self.user_name,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return (
            f"<Prediction match_id={self.match_id} "
            f"winner={self.predicted_winner} "
            f"{self.home_score_prediction}-{self.away_score_prediction}>"
        )
