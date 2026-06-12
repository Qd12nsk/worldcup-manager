"""Fixtures compartidas para toda la suite de pruebas."""

import pytest

from app import create_app
from app.extensions import db as _db
from app.models.match import Match
from app.models.prediction import Prediction


@pytest.fixture(scope="session")
def app():
    """Crea la aplicación Flask con configuración de pruebas (SQLite en memoria)."""
    application = create_app("testing")
    return application


@pytest.fixture(scope="session")
def db(app):
    """Crea todas las tablas al inicio de la sesión y las elimina al final."""
    with app.app_context():
        _db.create_all()
        yield _db
        _db.drop_all()


@pytest.fixture(scope="function")
def db_session(db, app):
    """Provee una sesión limpia por cada función de prueba (rollback al final)."""
    with app.app_context():
        connection = db.engine.connect()
        transaction = connection.begin()
        yield db.session
        db.session.remove()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(app):
    """Cliente HTTP de prueba de Flask."""
    with app.test_client() as c:
        with app.app_context():
            yield c


# ── Factories de datos de prueba ───────────────────────────────────────────────

@pytest.fixture
def sample_match(db_session):
    """Partido de ejemplo persistido en la BD de prueba."""
    match = Match(
        external_id="TEST_001",
        home_team="Argentina",
        away_team="France",
        stage="Final",
        group_name=None,
        venue="Lusail Stadium",
        city="Lusail",
        home_score=3,
        away_score=3,
        status="FINISHED",
    )
    db_session.add(match)
    db_session.commit()
    db_session.refresh(match)
    return match


@pytest.fixture
def sample_prediction(db_session, sample_match):
    """Predicción de ejemplo asociada al partido de ejemplo."""
    pred = Prediction(
        match_id=sample_match.id,
        predicted_winner="draw",
        home_score_prediction=2,
        away_score_prediction=2,
        user_name="TestUser",
        notes="Prueba de predicción",
    )
    db_session.add(pred)
    db_session.commit()
    db_session.refresh(pred)
    return pred
