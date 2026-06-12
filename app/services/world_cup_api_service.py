"""Adaptador para la API externa de fútbol con fallback a datos simulados.

Arquitectura del adaptador:
  - Si USE_MOCK_API=true  → devuelve los 64 partidos del Mundial 2022 embebidos.
  - Si USE_MOCK_API=false → consulta football-data.org (requiere FOOTBALL_API_KEY).
  - Si la API real falla   → hace fallback automático al mock.
"""

import logging
from datetime import datetime

import requests
from flask import current_app

from app.exceptions import ExternalAPIException

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Datos simulados — Mundial FIFA 2022 Qatar (todos los partidos)
# ──────────────────────────────────────────────────────────────────────────────
MOCK_MATCHES: list[dict] = [
    # ── GRUPO A ──────────────────────────────────────────────────────────────
    {"id": "WC22_001", "home_team": "Qatar", "away_team": "Ecuador",
     "match_date": "2022-11-20T17:00:00", "stage": "Group Stage", "group": "A",
     "venue": "Al Bayt Stadium", "city": "Al Khor",
     "home_score": 0, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_002", "home_team": "Senegal", "away_team": "Netherlands",
     "match_date": "2022-11-21T17:00:00", "stage": "Group Stage", "group": "A",
     "venue": "Al Thumama Stadium", "city": "Doha",
     "home_score": 0, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_003", "home_team": "Qatar", "away_team": "Senegal",
     "match_date": "2022-11-25T11:00:00", "stage": "Group Stage", "group": "A",
     "venue": "Al Thumama Stadium", "city": "Doha",
     "home_score": 1, "away_score": 3, "status": "FINISHED"},
    {"id": "WC22_004", "home_team": "Netherlands", "away_team": "Ecuador",
     "match_date": "2022-11-25T17:00:00", "stage": "Group Stage", "group": "A",
     "venue": "Khalifa International Stadium", "city": "Doha",
     "home_score": 1, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_005", "home_team": "Ecuador", "away_team": "Senegal",
     "match_date": "2022-11-29T18:00:00", "stage": "Group Stage", "group": "A",
     "venue": "Khalifa International Stadium", "city": "Doha",
     "home_score": 1, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_006", "home_team": "Netherlands", "away_team": "Qatar",
     "match_date": "2022-11-29T18:00:00", "stage": "Group Stage", "group": "A",
     "venue": "Al Bayt Stadium", "city": "Al Khor",
     "home_score": 2, "away_score": 0, "status": "FINISHED"},
    # ── GRUPO B ──────────────────────────────────────────────────────────────
    {"id": "WC22_007", "home_team": "England", "away_team": "Iran",
     "match_date": "2022-11-21T14:00:00", "stage": "Group Stage", "group": "B",
     "venue": "Khalifa International Stadium", "city": "Doha",
     "home_score": 6, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_008", "home_team": "USA", "away_team": "Wales",
     "match_date": "2022-11-21T20:00:00", "stage": "Group Stage", "group": "B",
     "venue": "Ahmad Bin Ali Stadium", "city": "Al Rayyan",
     "home_score": 1, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_009", "home_team": "Wales", "away_team": "Iran",
     "match_date": "2022-11-25T14:00:00", "stage": "Group Stage", "group": "B",
     "venue": "Ahmad Bin Ali Stadium", "city": "Al Rayyan",
     "home_score": 0, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_010", "home_team": "England", "away_team": "USA",
     "match_date": "2022-11-25T20:00:00", "stage": "Group Stage", "group": "B",
     "venue": "Al Bayt Stadium", "city": "Al Khor",
     "home_score": 0, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_011", "home_team": "Iran", "away_team": "USA",
     "match_date": "2022-11-29T22:00:00", "stage": "Group Stage", "group": "B",
     "venue": "Al Thumama Stadium", "city": "Doha",
     "home_score": 0, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_012", "home_team": "Wales", "away_team": "England",
     "match_date": "2022-11-29T22:00:00", "stage": "Group Stage", "group": "B",
     "venue": "Ahmad Bin Ali Stadium", "city": "Al Rayyan",
     "home_score": 0, "away_score": 3, "status": "FINISHED"},
    # ── GRUPO C ──────────────────────────────────────────────────────────────
    {"id": "WC22_013", "home_team": "Argentina", "away_team": "Saudi Arabia",
     "match_date": "2022-11-22T11:00:00", "stage": "Group Stage", "group": "C",
     "venue": "Lusail Stadium", "city": "Lusail",
     "home_score": 1, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_014", "home_team": "Mexico", "away_team": "Poland",
     "match_date": "2022-11-22T17:00:00", "stage": "Group Stage", "group": "C",
     "venue": "Stadium 974", "city": "Doha",
     "home_score": 0, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_015", "home_team": "Poland", "away_team": "Saudi Arabia",
     "match_date": "2022-11-26T14:00:00", "stage": "Group Stage", "group": "C",
     "venue": "Education City Stadium", "city": "Al Rayyan",
     "home_score": 2, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_016", "home_team": "Argentina", "away_team": "Mexico",
     "match_date": "2022-11-26T20:00:00", "stage": "Group Stage", "group": "C",
     "venue": "Lusail Stadium", "city": "Lusail",
     "home_score": 2, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_017", "home_team": "Poland", "away_team": "Argentina",
     "match_date": "2022-11-30T22:00:00", "stage": "Group Stage", "group": "C",
     "venue": "Stadium 974", "city": "Doha",
     "home_score": 0, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_018", "home_team": "Saudi Arabia", "away_team": "Mexico",
     "match_date": "2022-11-30T22:00:00", "stage": "Group Stage", "group": "C",
     "venue": "Lusail Stadium", "city": "Lusail",
     "home_score": 1, "away_score": 2, "status": "FINISHED"},
    # ── GRUPO D ──────────────────────────────────────────────────────────────
    {"id": "WC22_019", "home_team": "France", "away_team": "Australia",
     "match_date": "2022-11-22T20:00:00", "stage": "Group Stage", "group": "D",
     "venue": "Al Janoub Stadium", "city": "Al Wakrah",
     "home_score": 4, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_020", "home_team": "Denmark", "away_team": "Tunisia",
     "match_date": "2022-11-22T14:00:00", "stage": "Group Stage", "group": "D",
     "venue": "Education City Stadium", "city": "Al Rayyan",
     "home_score": 0, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_021", "home_team": "Tunisia", "away_team": "Australia",
     "match_date": "2022-11-26T11:00:00", "stage": "Group Stage", "group": "D",
     "venue": "Al Janoub Stadium", "city": "Al Wakrah",
     "home_score": 0, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_022", "home_team": "France", "away_team": "Denmark",
     "match_date": "2022-11-26T17:00:00", "stage": "Group Stage", "group": "D",
     "venue": "Stadium 974", "city": "Doha",
     "home_score": 2, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_023", "home_team": "Tunisia", "away_team": "France",
     "match_date": "2022-11-30T18:00:00", "stage": "Group Stage", "group": "D",
     "venue": "Education City Stadium", "city": "Al Rayyan",
     "home_score": 1, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_024", "home_team": "Australia", "away_team": "Denmark",
     "match_date": "2022-11-30T18:00:00", "stage": "Group Stage", "group": "D",
     "venue": "Al Janoub Stadium", "city": "Al Wakrah",
     "home_score": 1, "away_score": 0, "status": "FINISHED"},
    # ── GRUPO E ──────────────────────────────────────────────────────────────
    {"id": "WC22_025", "home_team": "Spain", "away_team": "Costa Rica",
     "match_date": "2022-11-23T17:00:00", "stage": "Group Stage", "group": "E",
     "venue": "Al Thumama Stadium", "city": "Doha",
     "home_score": 7, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_026", "home_team": "Germany", "away_team": "Japan",
     "match_date": "2022-11-23T14:00:00", "stage": "Group Stage", "group": "E",
     "venue": "Khalifa International Stadium", "city": "Doha",
     "home_score": 1, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_027", "home_team": "Japan", "away_team": "Costa Rica",
     "match_date": "2022-11-27T11:00:00", "stage": "Group Stage", "group": "E",
     "venue": "Ahmad Bin Ali Stadium", "city": "Al Rayyan",
     "home_score": 0, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_028", "home_team": "Spain", "away_team": "Germany",
     "match_date": "2022-11-27T20:00:00", "stage": "Group Stage", "group": "E",
     "venue": "Al Bayt Stadium", "city": "Al Khor",
     "home_score": 1, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_029", "home_team": "Japan", "away_team": "Spain",
     "match_date": "2022-12-01T22:00:00", "stage": "Group Stage", "group": "E",
     "venue": "Khalifa International Stadium", "city": "Doha",
     "home_score": 2, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_030", "home_team": "Costa Rica", "away_team": "Germany",
     "match_date": "2022-12-01T22:00:00", "stage": "Group Stage", "group": "E",
     "venue": "Al Bayt Stadium", "city": "Al Khor",
     "home_score": 2, "away_score": 4, "status": "FINISHED"},
    # ── GRUPO F ──────────────────────────────────────────────────────────────
    {"id": "WC22_031", "home_team": "Morocco", "away_team": "Croatia",
     "match_date": "2022-11-23T11:00:00", "stage": "Group Stage", "group": "F",
     "venue": "Al Bayt Stadium", "city": "Al Khor",
     "home_score": 0, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_032", "home_team": "Belgium", "away_team": "Canada",
     "match_date": "2022-11-23T20:00:00", "stage": "Group Stage", "group": "F",
     "venue": "Ahmad Bin Ali Stadium", "city": "Al Rayyan",
     "home_score": 1, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_033", "home_team": "Belgium", "away_team": "Morocco",
     "match_date": "2022-11-27T14:00:00", "stage": "Group Stage", "group": "F",
     "venue": "Al Thumama Stadium", "city": "Doha",
     "home_score": 0, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_034", "home_team": "Croatia", "away_team": "Canada",
     "match_date": "2022-11-27T17:00:00", "stage": "Group Stage", "group": "F",
     "venue": "Khalifa International Stadium", "city": "Doha",
     "home_score": 4, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_035", "home_team": "Croatia", "away_team": "Belgium",
     "match_date": "2022-12-01T18:00:00", "stage": "Group Stage", "group": "F",
     "venue": "Ahmad Bin Ali Stadium", "city": "Al Rayyan",
     "home_score": 0, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_036", "home_team": "Canada", "away_team": "Morocco",
     "match_date": "2022-12-01T18:00:00", "stage": "Group Stage", "group": "F",
     "venue": "Al Thumama Stadium", "city": "Doha",
     "home_score": 1, "away_score": 2, "status": "FINISHED"},
    # ── GRUPO G ──────────────────────────────────────────────────────────────
    {"id": "WC22_037", "home_team": "Brazil", "away_team": "Serbia",
     "match_date": "2022-11-24T20:00:00", "stage": "Group Stage", "group": "G",
     "venue": "Lusail Stadium", "city": "Lusail",
     "home_score": 2, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_038", "home_team": "Switzerland", "away_team": "Cameroon",
     "match_date": "2022-11-24T11:00:00", "stage": "Group Stage", "group": "G",
     "venue": "Al Janoub Stadium", "city": "Al Wakrah",
     "home_score": 1, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_039", "home_team": "Cameroon", "away_team": "Serbia",
     "match_date": "2022-11-28T11:00:00", "stage": "Group Stage", "group": "G",
     "venue": "Al Janoub Stadium", "city": "Al Wakrah",
     "home_score": 3, "away_score": 3, "status": "FINISHED"},
    {"id": "WC22_040", "home_team": "Brazil", "away_team": "Switzerland",
     "match_date": "2022-11-28T17:00:00", "stage": "Group Stage", "group": "G",
     "venue": "Stadium 974", "city": "Doha",
     "home_score": 1, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_041", "home_team": "Serbia", "away_team": "Switzerland",
     "match_date": "2022-12-02T22:00:00", "stage": "Group Stage", "group": "G",
     "venue": "Stadium 974", "city": "Doha",
     "home_score": 2, "away_score": 3, "status": "FINISHED"},
    {"id": "WC22_042", "home_team": "Cameroon", "away_team": "Brazil",
     "match_date": "2022-12-02T22:00:00", "stage": "Group Stage", "group": "G",
     "venue": "Lusail Stadium", "city": "Lusail",
     "home_score": 1, "away_score": 0, "status": "FINISHED"},
    # ── GRUPO H ──────────────────────────────────────────────────────────────
    {"id": "WC22_043", "home_team": "Portugal", "away_team": "Ghana",
     "match_date": "2022-11-24T17:00:00", "stage": "Group Stage", "group": "H",
     "venue": "Stadium 974", "city": "Doha",
     "home_score": 3, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_044", "home_team": "South Korea", "away_team": "Uruguay",
     "match_date": "2022-11-24T14:00:00", "stage": "Group Stage", "group": "H",
     "venue": "Education City Stadium", "city": "Al Rayyan",
     "home_score": 0, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_045", "home_team": "South Korea", "away_team": "Ghana",
     "match_date": "2022-11-28T14:00:00", "stage": "Group Stage", "group": "H",
     "venue": "Education City Stadium", "city": "Al Rayyan",
     "home_score": 2, "away_score": 3, "status": "FINISHED"},
    {"id": "WC22_046", "home_team": "Portugal", "away_team": "Uruguay",
     "match_date": "2022-11-28T20:00:00", "stage": "Group Stage", "group": "H",
     "venue": "Lusail Stadium", "city": "Lusail",
     "home_score": 2, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_047", "home_team": "South Korea", "away_team": "Portugal",
     "match_date": "2022-12-02T18:00:00", "stage": "Group Stage", "group": "H",
     "venue": "Education City Stadium", "city": "Al Rayyan",
     "home_score": 2, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_048", "home_team": "Ghana", "away_team": "Uruguay",
     "match_date": "2022-12-02T18:00:00", "stage": "Group Stage", "group": "H",
     "venue": "Al Janoub Stadium", "city": "Al Wakrah",
     "home_score": 0, "away_score": 2, "status": "FINISHED"},
    # ── OCTAVOS DE FINAL ─────────────────────────────────────────────────────
    {"id": "WC22_049", "home_team": "Netherlands", "away_team": "USA",
     "match_date": "2022-12-03T18:00:00", "stage": "Round of 16", "group": None,
     "venue": "Khalifa International Stadium", "city": "Doha",
     "home_score": 3, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_050", "home_team": "Argentina", "away_team": "Australia",
     "match_date": "2022-12-03T22:00:00", "stage": "Round of 16", "group": None,
     "venue": "Ahmad Bin Ali Stadium", "city": "Al Rayyan",
     "home_score": 2, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_051", "home_team": "France", "away_team": "Poland",
     "match_date": "2022-12-04T18:00:00", "stage": "Round of 16", "group": None,
     "venue": "Al Thumama Stadium", "city": "Doha",
     "home_score": 3, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_052", "home_team": "England", "away_team": "Senegal",
     "match_date": "2022-12-04T22:00:00", "stage": "Round of 16", "group": None,
     "venue": "Al Bayt Stadium", "city": "Al Khor",
     "home_score": 3, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_053", "home_team": "Japan", "away_team": "Croatia",
     "match_date": "2022-12-05T18:00:00", "stage": "Round of 16", "group": None,
     "venue": "Al Janoub Stadium", "city": "Al Wakrah",
     "home_score": 1, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_054", "home_team": "Brazil", "away_team": "South Korea",
     "match_date": "2022-12-05T22:00:00", "stage": "Round of 16", "group": None,
     "venue": "Stadium 974", "city": "Doha",
     "home_score": 4, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_055", "home_team": "Morocco", "away_team": "Spain",
     "match_date": "2022-12-06T18:00:00", "stage": "Round of 16", "group": None,
     "venue": "Education City Stadium", "city": "Al Rayyan",
     "home_score": 0, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_056", "home_team": "Portugal", "away_team": "Switzerland",
     "match_date": "2022-12-06T22:00:00", "stage": "Round of 16", "group": None,
     "venue": "Lusail Stadium", "city": "Lusail",
     "home_score": 6, "away_score": 1, "status": "FINISHED"},
    # ── CUARTOS DE FINAL ─────────────────────────────────────────────────────
    {"id": "WC22_057", "home_team": "Croatia", "away_team": "Brazil",
     "match_date": "2022-12-09T18:00:00", "stage": "Quarter-finals", "group": None,
     "venue": "Education City Stadium", "city": "Al Rayyan",
     "home_score": 1, "away_score": 1, "status": "FINISHED"},
    {"id": "WC22_058", "home_team": "Netherlands", "away_team": "Argentina",
     "match_date": "2022-12-09T22:00:00", "stage": "Quarter-finals", "group": None,
     "venue": "Lusail Stadium", "city": "Lusail",
     "home_score": 2, "away_score": 2, "status": "FINISHED"},
    {"id": "WC22_059", "home_team": "Morocco", "away_team": "Portugal",
     "match_date": "2022-12-10T18:00:00", "stage": "Quarter-finals", "group": None,
     "venue": "Al Thumama Stadium", "city": "Doha",
     "home_score": 1, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_060", "home_team": "England", "away_team": "France",
     "match_date": "2022-12-10T22:00:00", "stage": "Quarter-finals", "group": None,
     "venue": "Al Bayt Stadium", "city": "Al Khor",
     "home_score": 1, "away_score": 2, "status": "FINISHED"},
    # ── SEMIFINALES ──────────────────────────────────────────────────────────
    {"id": "WC22_061", "home_team": "Argentina", "away_team": "Croatia",
     "match_date": "2022-12-13T22:00:00", "stage": "Semi-finals", "group": None,
     "venue": "Lusail Stadium", "city": "Lusail",
     "home_score": 3, "away_score": 0, "status": "FINISHED"},
    {"id": "WC22_062", "home_team": "France", "away_team": "Morocco",
     "match_date": "2022-12-14T22:00:00", "stage": "Semi-finals", "group": None,
     "venue": "Al Bayt Stadium", "city": "Al Khor",
     "home_score": 2, "away_score": 0, "status": "FINISHED"},
    # ── TERCER LUGAR ─────────────────────────────────────────────────────────
    {"id": "WC22_063", "home_team": "Croatia", "away_team": "Morocco",
     "match_date": "2022-12-17T18:00:00", "stage": "Third Place", "group": None,
     "venue": "Khalifa International Stadium", "city": "Doha",
     "home_score": 2, "away_score": 1, "status": "FINISHED"},
    # ── FINAL ────────────────────────────────────────────────────────────────
    {"id": "WC22_064", "home_team": "Argentina", "away_team": "France",
     "match_date": "2022-12-18T18:00:00", "stage": "Final", "group": None,
     "venue": "Lusail Stadium", "city": "Lusail",
     "home_score": 3, "away_score": 3, "status": "FINISHED"},
]


class WorldCupAPIService:
    """Servicio adaptador para la fuente de datos de partidos del Mundial.

    Decide si obtener los partidos desde la API real de football-data.org
    o desde los datos simulados integrados en esta clase.
    """

    def __init__(
        self,
        api_url: str | None = None,
        api_key: str | None = None,
        use_mock: bool | None = None,
    ) -> None:
        cfg = current_app.config
        self.api_url = api_url or cfg.get("FOOTBALL_API_URL", "")
        self.api_key = api_key or cfg.get("FOOTBALL_API_KEY", "")
        self.use_mock = use_mock if use_mock is not None else cfg.get("USE_MOCK_API", True)

    # ── Punto de entrada público ──────────────────────────────────────────────

    def fetch_matches(self) -> list[dict]:
        """Obtiene la lista de partidos desde la fuente configurada.

        Returns:
            Lista de diccionarios con los datos de cada partido.
        """
        if self.use_mock:
            logger.info("Usando datos simulados del Mundial 2022 (%d partidos).", len(MOCK_MATCHES))
            return MOCK_MATCHES
        return self._fetch_from_api()

    # ── Adaptador API real ────────────────────────────────────────────────────

    def _fetch_from_api(self) -> list[dict]:
        """Consulta la API football-data.org y mapea la respuesta al formato interno."""
        if not self.api_key:
            logger.warning("FOOTBALL_API_KEY no configurada. Usando datos simulados.")
            return MOCK_MATCHES
        try:
            headers = {"X-Auth-Token": self.api_key}
            url = f"{self.api_url}/competitions/WC/matches"
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            raw = response.json()
            parsed = self._parse_api_response(raw)
            logger.info("API real devolvió %d partidos.", len(parsed))
            return parsed
        except requests.Timeout:
            logger.error("Timeout al consultar la API. Usando mock.")
            return MOCK_MATCHES
        except requests.HTTPError as exc:
            logger.error("HTTP %s al consultar la API. Usando mock.", exc.response.status_code)
            return MOCK_MATCHES
        except requests.RequestException as exc:
            logger.error("Error de red: %s. Usando mock.", exc)
            return MOCK_MATCHES

    def _parse_api_response(self, data: dict) -> list[dict]:
        """Transforma la respuesta de football-data.org al formato interno."""
        result = []
        for m in data.get("matches", []):
            score = m.get("score", {}).get("fullTime", {})
            result.append({
                "id": str(m["id"]),
                "home_team": m["homeTeam"]["name"],
                "away_team": m["awayTeam"]["name"],
                "match_date": m.get("utcDate", ""),
                "stage": m.get("stage", "").replace("_", " ").title(),
                "group": m.get("group") or None,
                "venue": m.get("venue", ""),
                "city": "",
                "home_score": score.get("home"),
                "away_score": score.get("away"),
                "status": m.get("status", "SCHEDULED"),
            })
        return result
