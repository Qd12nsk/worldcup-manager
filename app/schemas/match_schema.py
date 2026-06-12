"""Schema Marshmallow para el modelo Match (DTO de salida)."""

from marshmallow import Schema, fields, validate


class MatchSchema(Schema):
    """Schema de serialización para la respuesta de un partido.

    Usado como DTO de salida; no valida entrada (los partidos vienen de la API).
    """

    id = fields.Int(dump_only=True)
    external_id = fields.Str(dump_only=True)
    home_team = fields.Str(required=True)
    away_team = fields.Str(required=True)
    match_date = fields.DateTime(allow_none=True, dump_only=True)
    stage = fields.Str(allow_none=True)
    group_name = fields.Str(allow_none=True)
    venue = fields.Str(allow_none=True)
    city = fields.Str(allow_none=True)
    home_score = fields.Int(allow_none=True)
    away_score = fields.Int(allow_none=True)
    status = fields.Str(
        validate=validate.OneOf(["SCHEDULED", "LIVE", "FINISHED", "POSTPONED"])
    )
    result = fields.Str(allow_none=True, dump_only=True)
    predictions_count = fields.Int(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


match_schema = MatchSchema()
matches_schema = MatchSchema(many=True)
