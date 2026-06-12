# World Cup Manager — API REST Flask/PostgreSQL

Aplicación web para la gestión de partidos y predicciones del **Mundial FIFA 2022 Qatar**, construida con arquitectura de **3 capas** estrictamente separadas.

---

## Arquitectura del Sistema

### Diagrama de Capas (Mermaid)

```mermaid
graph TB
    subgraph "CAPA 1 — PRESENTACIÓN"
        direction LR
        MC[MatchController<br/>Blueprint Flask]
        PC[PredictionController<br/>Blueprint Flask]
        SC[SystemController<br/>Blueprint Flask]
    end

    subgraph "CAPA 2 — LÓGICA DE NEGOCIO"
        direction LR
        MS[MatchService]
        PS[PredictionService]
        API[WorldCupAPIService<br/>Adaptador API externa]
    end

    subgraph "CAPA 3 — ACCESO A DATOS"
        direction LR
        BR[BaseRepository]
        MR[MatchRepository]
        PR[PredictionRepository]
    end

    subgraph "PERSISTENCIA"
        DB[(PostgreSQL)]
    end

    subgraph "EXTERNO"
        EXT[football-data.org<br/>o Mock Data]
    end

    MC --> MS
    PC --> PS
    SC --> MS
    MS --> MR
    MS --> API
    PS --> PR
    PS --> MR
    MR --> BR
    PR --> BR
    BR --> DB
    API --> EXT
```

### Diagrama Entidad-Relación (Mermaid)

```mermaid
erDiagram
    MATCHES {
        int     id           PK
        varchar external_id  UK "ID de la API externa"
        varchar home_team
        varchar away_team
        timestamp match_date
        varchar stage        "Group Stage | Round of 16 | ..."
        varchar group_name   "A-H o NULL"
        varchar venue
        varchar city
        int     home_score   "NULL si no jugado"
        int     away_score   "NULL si no jugado"
        varchar status       "SCHEDULED|LIVE|FINISHED"
        timestamp created_at
        timestamp updated_at
    }

    PREDICTIONS {
        int     id                       PK
        int     match_id                 FK
        varchar predicted_winner         "home|away|draw"
        int     home_score_prediction
        int     away_score_prediction
        varchar user_name
        text    notes
        timestamp created_at
        timestamp updated_at
    }

    MATCHES ||--o{ PREDICTIONS : "tiene"
```

---

## Responsabilidades de Cada Capa

| Capa | Archivos | Responsabilidad |
|------|----------|-----------------|
| **Presentación** | `controllers/` | Recibir HTTP, deserializar JSON, invocar servicios, devolver respuestas JSON |
| **Negocio** | `services/` | Orquestar lógica de dominio, validaciones de negocio, coordinar repositorios |
| **Datos** | `repositories/` | CRUD sobre la BD, consultas SQL vía SQLAlchemy ORM |
| **Modelos** | `models/` | Definición de tablas y propiedades calculadas |
| **Schemas** | `schemas/` | Serialización/deserialización (DTOs) con Marshmallow |
| **Excepciones** | `exceptions/` | Jerarquía de errores y manejadores centralizados |

---

## Flujo Completo de Datos

```
Cliente HTTP
    │ POST /api/v1/predictions/
    ▼
[PredictionController]   ← Capa Presentación
    │ Deserializa JSON con PredictionCreateSchema (Marshmallow)
    │ Llama a PredictionService.create_prediction(data)
    ▼
[PredictionService]      ← Capa de Negocio
    │ Verifica que el partido exista (MatchRepository.get_by_id)
    │ Aplica reglas: ganador ↔ marcador consistente, scores >= 0
    │ Construye instancia Prediction
    │ Llama a PredictionRepository.save(prediction)
    ▼
[PredictionRepository]   ← Capa de Datos
    │ db.session.add(entity) + db.session.commit()
    ▼
[PostgreSQL]             ← Persistencia
    │ INSERT INTO predictions ...
    ▼
[PredictionService]      → retorna Prediction guardada
[PredictionController]   → serializa con to_dict() → JSON 201
```

---

## Estructura de Carpetas

```
worldcup_manager/
├── app/
│   ├── __init__.py              # Application Factory + seed automático
│   ├── config.py                # Configuraciones por entorno
│   ├── extensions.py            # Instancias db (SQLAlchemy)
│   ├── models/
│   │   ├── match.py             # Modelo Match (tabla matches)
│   │   └── prediction.py        # Modelo Prediction (tabla predictions)
│   ├── repositories/
│   │   ├── base_repository.py   # CRUD genérico
│   │   ├── match_repository.py  # Consultas de partidos
│   │   └── prediction_repository.py
│   ├── services/
│   │   ├── world_cup_api_service.py  # Adaptador API + 64 partidos mock
│   │   ├── match_service.py          # Lógica de partidos
│   │   └── prediction_service.py     # Lógica y validación de predicciones
│   ├── schemas/
│   │   ├── match_schema.py      # DTO Match (Marshmallow)
│   │   └── prediction_schema.py # DTO Prediction + validación entrada
│   ├── controllers/
│   │   ├── match_controller.py      # Blueprint /api/v1/matches
│   │   ├── prediction_controller.py # Blueprint /api/v1/predictions
│   │   └── system_controller.py     # Blueprint /api/v1/system
│   └── exceptions/
│       ├── __init__.py          # Jerarquía de excepciones
│       └── handlers.py          # Registro global de errores HTTP
├── tests/
│   ├── conftest.py              # Fixtures pytest (app, db, client, mocks)
│   ├── test_match_service.py    # Unit tests MatchService + modelo
│   ├── test_prediction_service.py # Unit tests PredictionService
│   └── test_api_endpoints.py    # Integration tests endpoints REST
├── migrations/
│   └── create_tables.sql        # DDL manual PostgreSQL
├── run.py                       # Punto de entrada
├── pytest.ini
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Endpoints REST

### Partidos

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/v1/matches/` | Listar todos los partidos |
| `GET` | `/api/v1/matches/?stage=Final` | Filtrar por fase |
| `GET` | `/api/v1/matches/?team=Argentina` | Filtrar por equipo |
| `GET` | `/api/v1/matches/<id>` | Obtener partido por ID |
| `GET` | `/api/v1/matches/<id>/predictions` | Predicciones + estadísticas del partido |
| `GET` | `/api/v1/matches/stages/list` | Listar fases disponibles |

### Predicciones

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/v1/predictions/` | Listar todas las predicciones |
| `GET` | `/api/v1/predictions/?user=Juan` | Filtrar por usuario |
| `GET` | `/api/v1/predictions/<id>` | Obtener predicción por ID |
| `POST` | `/api/v1/predictions/` | Registrar nueva predicción |
| `PUT` | `/api/v1/predictions/<id>` | Actualizar predicción |
| `DELETE` | `/api/v1/predictions/<id>` | Eliminar predicción |

### Sistema

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/v1/system/health` | Estado del servicio y BD |
| `POST` | `/api/v1/system/sync` | Sincronizar partidos desde API |
| `GET` | `/api/docs/` | Documentación Swagger/OpenAPI UI |

### Ejemplo: Crear predicción

```json
POST /api/v1/predictions/
Content-Type: application/json

{
    "match_id": 64,
    "predicted_winner": "home",
    "home_score_prediction": 3,
    "away_score_prediction": 2,
    "user_name": "Juanito",
    "notes": "Argentina campeón con gol de Messi"
}
```

**Respuesta 201:**
```json
{
    "success": true,
    "message": "Predicción registrada exitosamente.",
    "data": {
        "id": 1,
        "match_id": 64,
        "predicted_winner": "home",
        "home_score_prediction": 3,
        "away_score_prediction": 2,
        "user_name": "Juanito",
        "notes": "Argentina campeón con gol de Messi",
        "created_at": "2024-01-15T10:30:00",
        "updated_at": "2024-01-15T10:30:00"
    }
}
```

---

## Instrucciones de Despliegue

### Opción 1: Docker Compose (Recomendado)

```bash
# 1. Clonar/copiar el proyecto
cd worldcup_manager

# 2. Copiar variables de entorno
cp .env.example .env

# 3. Construir e iniciar servicios
docker-compose up --build

# 4. Verificar que está corriendo
curl http://localhost:5000/api/v1/system/health

# 5. Ver documentación Swagger
# Abrir en navegador: http://localhost:5000/api/docs/
```

### Opción 2: Ejecución local

```bash
# 1. Crear entorno virtual
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/Mac

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus valores de BD

# 4. Iniciar PostgreSQL (o usa Docker solo para la BD)
docker run -d --name wc_db \
  -e POSTGRES_DB=worldcup_db \
  -e POSTGRES_USER=worldcup \
  -e POSTGRES_PASSWORD=worldcup \
  -p 5432:5432 \
  postgres:15-alpine

# 5. Ejecutar la aplicación
python run.py
```

### Ejecutar pruebas

```bash
# Todas las pruebas
pytest

# Con reporte de cobertura
pip install pytest-cov
pytest --cov=app --cov-report=html

# Solo tests unitarios
pytest tests/test_match_service.py tests/test_prediction_service.py -v
```

---

## Variables de Entorno

| Variable | Valor por defecto | Descripción |
|----------|-------------------|-------------|
| `FLASK_ENV` | `development` | Entorno (`development`/`testing`/`production`) |
| `SECRET_KEY` | *cambia esto* | Clave secreta Flask |
| `DATABASE_URL` | `postgresql://...` | URL de conexión PostgreSQL |
| `USE_MOCK_API` | `true` | `true` = datos simulados, `false` = API real |
| `FOOTBALL_API_KEY` | vacío | Clave para football-data.org |
| `FOOTBALL_API_URL` | `https://api.football-data.org/v4` | URL base de la API |

---

## Buenas Prácticas Implementadas

- **Seguridad**: Usuario no-root en Docker, `SECRET_KEY` por variable de entorno, no hay SQL crudo expuesto.
- **Separación de responsabilidades**: Ninguna capa accede directamente a los recursos de otra capa inferior que no le corresponde.
- **Idempotencia**: La sincronización de partidos es segura para ejecutar múltiples veces (no duplica por `external_id`).
- **Manejo de errores**: Todas las excepciones se capturan en un manejador centralizado que devuelve JSON estructurado.
- **Validaciones en dos niveles**: Schema Marshmallow (formato) + Service layer (reglas de negocio).
- **Health check**: Endpoint `/health` y Docker HEALTHCHECK configurados.
- **Documentación automática**: Swagger UI disponible en `/api/docs/`.
