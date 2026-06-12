"""Schemas Marshmallow para el modelo Prediction."""

from marshmallow import Schema, fields, validate, validates_schema, ValidationError


class PredictionSchema(Schema):
    """Schema de serialización para la respuesta de una predicción (DTO de salida)."""

    id = fields.Int(dump_only=True)
    match_id = fields.Int(required=True)
    predicted_winner = fields.Str(required=True)
    home_score_prediction = fields.Int(required=True)
    away_score_prediction = fields.Int(required=True)
    user_name = fields.Str(allow_none=True)
    notes = fields.Str(allow_none=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class PredictionCreateSchema(Schema):
    """Schema de validación para crear o actualizar una predicción (DTO de entrada).

    Aplica validaciones de formato. Las reglas de negocio se validan en el servicio.
    """

    match_id = fields.Int(required=True, strict=True)
    predicted_winner = fields.Str(
        required=True,
        validate=validate.OneOf(
            ["home", "away", "draw"],
            error="Debe ser 'home', 'away' o 'draw'.",
        ),
    )
    home_score_prediction = fields.Int(
        required=True,
        strict=True,
        validate=validate.Range(min=0, error="El marcador no puede ser negativo."),
    )
    away_score_prediction = fields.Int(
        required=True,
        strict=True,
        validate=validate.Range(min=0, error="El marcador no puede ser negativo."),
    )
    user_name = fields.Str(
        load_default=None,
        validate=validate.Length(max=100, error="Máximo 100 caracteres."),
    )
    notes = fields.Str(load_default=None)

    @validates_schema
    def validate_winner_consistency(self, data, **kwargs):
        """Valida que el ganador predicho coincida con el marcador predicho."""
        winner = data.get("predicted_winner")
        home = data.get("home_score_prediction")
        away = data.get("away_score_prediction")
        if home is None or away is None or winner is None:
            return
        if winner == "home" and home <= away:
            raise ValidationError(
                "Si predice victoria local, el marcador local debe ser mayor.",
                field_name="predicted_winner",
            )
        if winner == "away" and away <= home:
            raise ValidationError(
                "Si predice victoria visitante, el marcador visitante debe ser mayor.",
                field_name="predicted_winner",
            )
        if winner == "draw" and home != away:
            raise ValidationError(
                "Si predice empate, ambos marcadores deben ser iguales.",
                field_name="predicted_winner",
            )


class PredictionUpdateSchema(Schema):
    """Schema para actualización parcial de una predicción."""

    predicted_winner = fields.Str(
        validate=validate.OneOf(["home", "away", "draw"])
    )
    home_score_prediction = fields.Int(
        strict=True,
        validate=validate.Range(min=0),
    )
    away_score_prediction = fields.Int(
        strict=True,
        validate=validate.Range(min=0),
    )
    user_name = fields.Str(allow_none=True, validate=validate.Length(max=100))
    notes = fields.Str(allow_none=True)


prediction_schema = PredictionSchema()
predictions_schema = PredictionSchema(many=True)
prediction_create_schema = PredictionCreateSchema()
prediction_update_schema = PredictionUpdateSchema()
