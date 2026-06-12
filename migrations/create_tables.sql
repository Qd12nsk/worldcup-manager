-- ============================================================
-- Script DDL: World Cup Manager
-- Base de datos: PostgreSQL 15+
-- Descripción: Crea las tablas necesarias para la aplicación.
--              SQLAlchemy también puede crearlas automáticamente
--              en el primer arranque; este script es una
--              alternativa declarativa para migraciones manuales.
-- ============================================================

-- ── Tabla: matches ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS matches (
    id          SERIAL          PRIMARY KEY,
    external_id VARCHAR(100)    NOT NULL UNIQUE,
    home_team   VARCHAR(100)    NOT NULL,
    away_team   VARCHAR(100)    NOT NULL,
    match_date  TIMESTAMP       NULL,
    stage       VARCHAR(60)     NULL,
    group_name  VARCHAR(20)     NULL,
    venue       VARCHAR(150)    NULL,
    city        VARCHAR(100)    NULL,
    home_score  INTEGER         NULL,
    away_score  INTEGER         NULL,
    status      VARCHAR(20)     NOT NULL DEFAULT 'SCHEDULED'
                                CHECK (status IN ('SCHEDULED','LIVE','FINISHED','POSTPONED')),
    created_at  TIMESTAMP       NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMP       NOT NULL DEFAULT NOW()
);

-- Índices para consultas frecuentes
CREATE INDEX IF NOT EXISTS idx_matches_external_id ON matches(external_id);
CREATE INDEX IF NOT EXISTS idx_matches_status       ON matches(status);
CREATE INDEX IF NOT EXISTS idx_matches_stage        ON matches(stage);
CREATE INDEX IF NOT EXISTS idx_matches_match_date   ON matches(match_date);

-- ── Tabla: predictions ──────────────────────────────────────
CREATE TABLE IF NOT EXISTS predictions (
    id                      SERIAL      PRIMARY KEY,
    match_id                INTEGER     NOT NULL
                                        REFERENCES matches(id) ON DELETE CASCADE,
    predicted_winner        VARCHAR(10) NOT NULL
                                        CHECK (predicted_winner IN ('home','away','draw')),
    home_score_prediction   INTEGER     NOT NULL CHECK (home_score_prediction >= 0),
    away_score_prediction   INTEGER     NOT NULL CHECK (away_score_prediction >= 0),
    user_name               VARCHAR(100) NULL,
    notes                   TEXT        NULL,
    created_at              TIMESTAMP   NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMP   NOT NULL DEFAULT NOW()
);

-- Índices
CREATE INDEX IF NOT EXISTS idx_predictions_match_id  ON predictions(match_id);
CREATE INDEX IF NOT EXISTS idx_predictions_user_name ON predictions(user_name);

-- ── Trigger: updated_at automático ──────────────────────────
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_matches_updated_at     ON matches;
DROP TRIGGER IF EXISTS trg_predictions_updated_at ON predictions;

CREATE TRIGGER trg_matches_updated_at
    BEFORE UPDATE ON matches
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_predictions_updated_at
    BEFORE UPDATE ON predictions
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ── Comentarios de documentación ────────────────────────────
COMMENT ON TABLE  matches                       IS 'Partidos del Mundial FIFA 2022';
COMMENT ON COLUMN matches.external_id           IS 'ID único proveniente de la API externa';
COMMENT ON COLUMN matches.status                IS 'SCHEDULED | LIVE | FINISHED | POSTPONED';
COMMENT ON COLUMN matches.group_name            IS 'Grupo A-H (NULL en fase eliminatoria)';

COMMENT ON TABLE  predictions                   IS 'Predicciones de usuarios sobre partidos';
COMMENT ON COLUMN predictions.predicted_winner  IS 'home | away | draw';
COMMENT ON COLUMN predictions.home_score_prediction IS 'Marcador local predicho (>= 0)';
COMMENT ON COLUMN predictions.away_score_prediction IS 'Marcador visitante predicho (>= 0)';
