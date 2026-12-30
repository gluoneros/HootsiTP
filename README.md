# HootsiTP

Sistema de inventario (mercancía y enseres) construido con Flask + SQLAlchemy sobre PostgreSQL.
Expone API REST `/api/v1`, vistas web con login por sesión, migraciones con Flask-Migrate/Alembic
y despliegue Docker con `gunicorn`.

## Requisitos

- Python >= 3.12
- Docker y Docker Compose (para el arranque completo con PostgreSQL)
- PostgreSQL 16 solo si ejecutas la app sin Docker

## Configuración (`.env`)

Copia `.env.example` a `.env` y ajusta los valores. Variables usadas por `docker-compose.yml`:

| Variable | Descripción |
|---|---|
| `POSTGRES_USER` | Usuario de PostgreSQL |
| `POSTGRES_PASSWORD` | Contraseña de PostgreSQL |
| `POSTGRES_DB` | Base de datos |
| `DATABASE_URL` | URL SQLAlchemy/psycopg2 de la aplicación |
| `SECRET_KEY` | Clave de sesión Flask (usa un valor aleatorio) |
| `BCRYPT_LOG_ROUNDS` | Coste del hashing bcrypt (por defecto 12) |
| `ADMIN_EMAIL` | Email del administrador inicial del bootstrap (opcional) |
| `ADMIN_PASSWORD` | Contraseña del administrador inicial (mínimo 8 caracteres si se define) |
| `ADMIN_NAME` | Nombre del administrador inicial (por defecto "Administrador") |

## Arranque con Docker

```
docker compose up --build
```

Levanta PostgreSQL 16 (imagen `postgres:16-alpine`, volumen `pgdata`) y la app. El entrypoint
(`docker-entrypoint.sh`) ejecuta antes de iniciar gunicorn:

1. `flask --app wsgi db upgrade` — aplica las migraciones Alembic de `migrations/` (idempotente).
2. `flask --app wsgi bootstrap-admin` — crea el administrador inicial desde `ADMIN_EMAIL`/`ADMIN_PASSWORD`/`ADMIN_NAME` si están definidos y el email no existe ya (idempotente).
3. `gunicorn -b 0.0.0.0:5000 wsgi:app` — servidor de la aplicación.

La app queda disponible en `http://localhost:5000` (login web en `/login`, health check en `/health`).

## Ejecución manual (sin Docker)

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # ajusta DATABASE_URL y SECRET_KEY
flask --app wsgi db upgrade
flask --app wsgi bootstrap-admin
flask --app wsgi run
```

## Pruebas

Suite completa en local (SQLite en memoria):

```
python3 -m pytest -q
```

Suite completa contra PostgreSQL 16 real (incluye el escenario de concurrencia `ESC-009` y no omite pruebas):

```
bash scripts/test-postgres.sh
```

El script levanta un contenedor PostgreSQL efímero, exporta `TEST_DATABASE_URL`, ejecuta
`python3 -m pytest -q` y limpia el contenedor al terminar. Requiere Docker en ejecución.

## Estructura del proyecto

- `hootsitp/` — paquete de la aplicación: factory `create_app()`, modelos, auth/RBAC, API `/api/v1`, web y servicios.
- `migrations/` — migraciones Alembic (esquema versionado).
- `templates/` — plantillas Jinja (layout, login).
- `tests/` — suite pytest (SQLite en memoria por defecto; PostgreSQL con `TEST_DATABASE_URL`).
- `scripts/test-postgres.sh` — pruebas contra PostgreSQL efímero en Docker.
- `Dockerfile`, `docker-entrypoint.sh`, `docker-compose.yml` — despliegue.
- `wsgi.py` — punto de entrada `wsgi:app` para gunicorn.
- `app.py`, `index.py`, `config.py`, `utils/`, `models/`, `routes/` — wrappers legacy de compatibilidad.
- `docs/` — especificación (`spec.md`), arquitectura (`arquitectura.md`) y documentación de sprints.
