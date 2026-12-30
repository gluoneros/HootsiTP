# Backlog — Sprint 001: Fundación, PostgreSQL, Auth y Mercancía

<!-- mapa:inicio -->
## Mapa de progreso
**10/10 tickets · 31/31 SP**

- S001-G1 `████████` 3/3
- S001-G2 `████████` 4/4
- S001-G3 `████████` 2/2
- S001-G90 `████████` 1/1

**Siguiente acción:** Sprint completado
**Bloqueados:** ninguno
<!-- mapa:fin -->

**Objetivo:** Establecer una fundación limpia sobre Flask (`create_app`) y PostgreSQL, eliminar la duplicación y el borrado por `GET`, implementar autenticación/RBAC y catálogos base, y entregar el primer flujo vertical de artículos y movimientos de mercancía con pruebas automáticas.
**Fechas:** 2026-12-29 → 2027-01-12 (2 semanas, preliminar)
**Capacidad Planificada:** 32 SP (29 SP asignados; estimación preliminar sin velocidad histórica)
**Referencias:** `docs/spec.md` · `docs/arquitectura.md` · `docs/brechas.md` · `docs/documentacion-backlog-sprint001.md`
**Comando de pruebas:** `pytest -q`

---

## S001-G1 — Fundación Flask, PostgreSQL y limpieza legacy

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S001-T1 | App factory Flask, config por entorno y modelos base PostgreSQL | 5 | — | ✅ |
| S001-T2 | Docker Compose PostgreSQL, requirements.txt y entrada WSGI | 3 | S001-T1 | ✅ |
| S001-T3 | Retirar duplicación legacy y borrado físico por GET | 2 | S001-T1 | ✅ |

### [S001-T1] App factory Flask, config por entorno y modelos base PostgreSQL
- Historia o requisito: RF-003, RF-009, RF-012, RF-013, RNF-004, RNF-005
- Cambio: Crear paquete `hootsitp/` con instancia única `db = SQLAlchemy()`, configuración leída desde variables de entorno (sin MySQL ni credenciales hardcodeadas), manejadores JSON uniformes de error (`400/401/403/404/409`), modelos base del MVP (`User`, `Location`, `Category`, `CategoryField`, `Item`, `Movement`), ruta `GET /health` y base `pytest`.
- Archivos: crear `hootsitp/__init__.py` · crear `hootsitp/config.py` · crear `hootsitp/extensions.py` · crear `hootsitp/errors.py` · crear `hootsitp/models/__init__.py` · crear `hootsitp/models/user.py` · crear `hootsitp/models/catalog.py` · crear `hootsitp/models/item.py` · crear `hootsitp/models/movement.py` · crear `tests/conftest.py` · crear `tests/test_app_factory.py`
- Interfaces: recibe nada; entrega `create_app(config_override: dict | None = None) -> Flask`, `db: SQLAlchemy`, `error_response(code: str, message: str, status: int, details: dict | None = None)` y modelos `User`, `Location`, `Category`, `CategoryField`, `Item`, `Movement`.
- Criterios de aceptación:
  - [x] [CA-1] `create_app()` carga `DATABASE_URL` y `SECRET_KEY` desde entorno (o `config_override`), usa una única instancia `db` ligada con `db.init_app(app)` y responde `200 {"status": "ok"}` en `GET /health`.
  - [x] [CA-2] `Item` conserva los 5 campos base (`name`, `price`, `serial_number`, `manufacturer`, `description`), no define `mac_address` como columna fija, incluye `attributes` (`JSON().with_variant(JSONB(), "postgresql")`), `stock` (entero, default `0`), `status` (nullable para enseres) y `active` (boolean, default `True`).
  - [x] [CA-3] Los errores HTTP `400`, `401`, `403`, `404` y `409` en rutas `/api/*` devuelven JSON con forma exacta `{"error": {"code": str, "message": str, "details": dict}}`.
  - [x] [CA-4] Ningún archivo bajo `hootsitp/` referencia `mysql` ni incluye contraseñas o `SECRET_KEY` de producción hardcodeados.
  - [x] [CA-5] `create_app()` falla con `RuntimeError` o `ValueError` claro si falta `DATABASE_URL` fuera de modo testing.
- Pasos:
  - [x] 1. Crear `hootsitp/extensions.py` con `db = SQLAlchemy()` y `hootsitp/config.py` leyendo `DATABASE_URL`, `SECRET_KEY`, `BCRYPT_LOG_ROUNDS` (default `12`) y `FLASK_ENV`/`TESTING`.
  - [x] 2. Crear `hootsitp/errors.py` con `APIError` y manejadores de error JSON uniformes (`RNF-005`) registrados solo para rutas `/api/` (sin romper redirecciones HTML).
  - [x] 3. Crear los modelos en `hootsitp/models/` (`User` con `email` único, `password_hash`, `role` en `admin`/`operador`, `active`; `Location` con `name` único, `area`, `description`, `active`; `Category` con `name` único, `kind` en `mercancia`/`enser`, `active`; `CategoryField` con `category_id`, `key`, `label`, `type`, `required`, `options`, `active`; `Item` con FK a `categories`, `locations`, `users`, campos base, `attributes` JSON/JSONB, `stock`, `status`, `active`; `Movement` con `item_id`, `user_id`, `location_id`, `responsible_id`, `type`, `event`, `quantity`, `status`, `reason`, `created_at`).
  - [x] 4. Crear `hootsitp/__init__.py` con `create_app(config_override=None)` que inicialice `db`, registre errores y exponga `GET /health`. Además crear `tests/conftest.py` (app con `sqlite:///:memory:` cuando no exista `TEST_DATABASE_URL`, fixture `client` y `db_session`) y `tests/test_app_factory.py` cubriendo CA-1 a CA-5.
  - [x] 5. Ejecutar `pytest -q` y registrar la evidencia en `.ticket-reporte.md`.
- Verificación: `pytest -q` → todos los tests de `tests/test_app_factory.py` en verde (exit 0).

### [S001-T2] Docker Compose PostgreSQL, requirements.txt y entrada WSGI
- Historia o requisito: RF-013, RNF-004, RNF-007
- Cambio: Sustituir MySQL por PostgreSQL 16 con volumen persistente y variables de entorno en `docker-compose.yml`, limpiar `Dockerfile` (sin etapa `alpine` descartada, ejecutando `gunicorn` en `0.0.0.0:5000` sin `debug=True`), actualizar `requirements.txt` (`psycopg2-binary`, `bcrypt`, `gunicorn`, `pytest`), crear `.env.example` y `wsgi.py`.
- Archivos: modificar `Dockerfile` · modificar `docker-compose.yml` · modificar `requirements.txt` · crear `.env.example` · crear `wsgi.py` · crear `tests/test_config_files.py`
- Interfaces: recibe `create_app()` de `S001-T1`; entrega `wsgi.app` y plantilla `.env.example` con `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DATABASE_URL`, `SECRET_KEY`, `BCRYPT_LOG_ROUNDS`.
- Criterios de aceptación:
  - [x] [CA-1] `docker-compose.yml` usa imagen `postgres:16-alpine`, declara volumen persistente nombrado para datos, elimina `mysql`/`contactsdb`/`MYSQL_ROOT_PASSWORD` y `links`, y pasa variables de entorno desde `.env` al servicio web.
  - [x] [CA-2] `Dockerfile` tiene una sola etapa Python actual (sin `alpine:3.20.2` huérfana ni `python:3.8`), instala `requirements.txt` y arranca `gunicorn` en `0.0.0.0:5000` apuntando a `wsgi:app` (sin `debug=True`).
  - [x] [CA-3] `requirements.txt` elimina `mysqlclient` e incluye `Flask`, `Flask-SQLAlchemy`, `SQLAlchemy`, `psycopg2-binary`, `bcrypt`, `python-dotenv`, `gunicorn` y `pytest`.
  - [x] [CA-4] `.env.example` documenta todas las variables requeridas con valores placeholder (sin secretos reales) y `wsgi.py` expone `app = create_app()`.
- Pasos:
  - [x] 1. Actualizar `requirements.txt` retirando `mysqlclient` y añadiendo `psycopg2-binary`, `bcrypt`, `gunicorn`, `pytest` (manteniendo compatibilidad con las versiones del entorno).
  - [x] 2. Crear `wsgi.py` que invoque `create_app()` de `hootsitp` (sin `app.run(debug=True)`) y crear `.env.example` con las variables de PostgreSQL y Flask.
  - [x] 3. Reescribir `Dockerfile` (imagen `python:3.12-slim` o compatible, `CMD ["gunicorn", "-b", "0.0.0.0:5000", "wsgi:app"]`) y `docker-compose.yml` (`postgres:16-alpine`, `healthcheck` con `pg_isready`, volumen `pgdata`, sin credenciales hardcodeadas).
  - [x] 4. Crear `tests/test_config_files.py` validando estáticamente CA-1 a CA-4 (sin necesidad de Docker daemon).
  - [x] 5. Ejecutar `pytest -q` y registrar la evidencia en `.ticket-reporte.md`.
- Verificación: `pytest -q` → todos los tests de `tests/test_config_files.py` y previos en verde (exit 0).

### [S001-T3] Retirar duplicación legacy y borrado físico por GET
- Historia o requisito: RF-009, RF-012, RNF-004
- Cambio: Eliminar el modelo `Inventory` duplicado, la instancia huérfana de `SQLAlchemy` y las rutas legacy de borrado físico por `GET` (`/delete/<id>`), dejando `app.py` e `index.py` como envoltorios delgados sobre `hootsitp.create_app()` sin `debug=True`.
- Archivos: modificar `app.py` · modificar `index.py` · modificar `routes/routes.py` · modificar `models/inventorys.py` · modificar `utils/db.py` · crear `tests/test_no_get_delete.py`
- Interfaces: recibe `create_app` y `db` de `S001-T1`; no entrega interfaces nuevas (compatibilidad mínima de importación para `app.app` y `utils.db.db`).
- Criterios de aceptación:
  - [x] [CA-1] `GET /delete/1` y `GET /api/v1/items/1/delete` responden `404` o `405` y no modifican la base de datos.
  - [x] [CA-2] `utils/db.py` re-exporta la única instancia `db` de `hootsitp.extensions` (`from hootsitp.extensions import db`) y `models/inventorys.py` ya no define una clase `Inventory` duplicada.
  - [x] [CA-3] `app.py` e `index.py` reutilizan `hootsitp.create_app()`, no ejecutan `db.create_all()` sobre una instancia huérfana y si tienen bloque `__main__` usan `host="0.0.0.0"` y `debug=False`.
  - [x] [CA-4] `routes/routes.py` ya no contiene rutas comentadas de borrado físico.
- Pasos:
  - [x] 1. Actualizar `utils/db.py` para re-exportar `db` desde `hootsitp.extensions` y limpiar `models/inventorys.py` (re-exportando `Item` desde `hootsitp.models`).
  - [x] 2. Limpiar `routes/routes.py` retirando los bloques comentados de `/delete/<id>`, `/edit` y `/`.
  - [x] 3. Reemplazar `app.py` e `index.py` por envoltorios delgados que importen `create_app` de `hootsitp` (solo ejecutando `app.run(host="0.0.0.0", port=5000, debug=False)` en `__main__`).
  - [x] 4. Crear `tests/test_no_get_delete.py` comprobando CA-1 a CA-4 (incluyendo identidad `utils.db.db is hootsitp.extensions.db`).
  - [x] 5. Ejecutar `pytest -q` y registrar la evidencia en `.ticket-reporte.md`.
- Verificación: `pytest -q` → todos los tests de `tests/test_no_get_delete.py` y previos en verde (exit 0).

---

## S001-G2 — Autenticación, roles y catálogos base (API REST)

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S001-T4 | Autenticación con bcrypt, sesiones y RBAC (admin/operador) | 3 | S001-T1, S001-T3 | ✅ |
| S001-T5 | API REST de usuarios (/api/v1/users) solo para admin | 3 | S001-T4 | ✅ |
| S001-T6 | API REST de ubicaciones (/api/v1/locations) con baja lógica | 3 | S001-T4 | ✅ |
| S001-T7 | API REST de categorías base (/api/v1/categories) | 2 | S001-T4 | ✅ |

### [S001-T4] Autenticación con bcrypt, sesiones y RBAC (admin/operador)
- Historia o requisito: RF-001, RF-002, RNF-003, RNF-005
- Cambio: Implementar hashing/verificación con `bcrypt` (factor de costo desde `BCRYPT_LOG_ROUNDS`), cookie de sesión compartida entre web y API (`DEC-01`), decoradores `login_required` y `roles_required`, endpoints `POST /api/v1/auth/login` y `POST /api/v1/auth/logout`, pantallas `/login` y `/logout`, y carga modular de sub-blueprints en `hootsitp/api/__init__.py` para permitir desarrollo paralelo.
- Archivos: crear `hootsitp/auth/__init__.py` · crear `hootsitp/auth/security.py` · crear `hootsitp/auth/decorators.py` · crear `hootsitp/api/__init__.py` · crear `hootsitp/api/auth.py` · crear `hootsitp/web/__init__.py` · crear `hootsitp/web/auth.py` · crear `templates/login.html` · modificar `hootsitp/__init__.py` · crear `tests/test_auth.py`
- Interfaces: recibe `User` y `error_response` de `S001-T1`; entrega `hash_password(plain: str) -> str`, `verify_password(plain: str, hashed: str) -> bool`, `login_required`, `roles_required(*roles: str)`, `get_current_user() -> User | None` y convención de auto-registro: cada módulo en `hootsitp/api/{users,locations,categories,items,movements}.py` expone `bp: Blueprint` sin prefijo `/api/v1` (el prefijo lo aplica `hootsitp/api/__init__.py`).
- Criterios de aceptación:
  - [x] [CA-1] `POST /api/v1/auth/login` valida `email` y `password` contra `password_hash` (`bcrypt`), rechaza credenciales inválidas o usuarios con `active=False` con `401` uniforme y en caso válido responde `200` con `{id, name, email, role}` sin incluir `password_hash`.
  - [x] [CA-2] `POST /api/v1/auth/logout` exige sesión válida (`401` si no), limpia la sesión y responde `200`.
  - [x] [CA-3] Rutas web protegidas redirigen a `/login` (`302`) sin sesión; rutas `/api/v1/*` protegidas responden `401` sin sesión y `403` si el rol no coincide con `roles_required`.
  - [x] [CA-4] `hootsitp/api/__init__.py` registra `auth` y carga con `importlib.util.find_spec` cualquier módulo existente entre `users`, `locations`, `categories`, `items`, `movements` usando su atributo `bp` bajo el prefijo `/api/v1`.
  - [x] [CA-5] `templates/login.html` muestra formulario de `email`/`password`, mensajes de error visibles y no desborda en ancho 360px.
- Pasos:
  - [x] 1. Crear `hootsitp/auth/security.py` con `hash_password` y `verify_password` usando `bcrypt` y `current_app.config["BCRYPT_LOG_ROUNDS"]`.
  - [x] 2. Crear `hootsitp/auth/decorators.py` con `get_current_user()`, `login_required` (distingue `/api/` → `401` JSON vs web → redirect `/login`) y `roles_required(*roles)`.
  - [x] 3. Crear `hootsitp/api/auth.py` (`POST /auth/login`, `POST /auth/logout`), `hootsitp/api/__init__.py` (registro bajo `/api/v1` con carga dinámica de `users`, `locations`, `categories`, `items`, `movements` según `DEC-03`), `hootsitp/web/auth.py` (`GET/POST /login`, `POST /logout`) y `templates/login.html`.
  - [x] 4. Registrar los blueprints `api` y `web` en `hootsitp/__init__.py` y crear `tests/test_auth.py` cubriendo CA-1 a CA-5 (incluyendo verificar que `password_hash` empieza con `$2` y nunca aparece en respuestas).
  - [x] 5. Ejecutar `pytest -q` y registrar la evidencia en `.ticket-reporte.md`.
- Verificación: `pytest -q` → todos los tests de `tests/test_auth.py` y previos en verde (exit 0).

### [S001-T5] API REST de usuarios (/api/v1/users) solo para admin
- Historia o requisito: RF-002, RF-009, RNF-003, RNF-005
- Cambio: Implementar el módulo `hootsitp/api/users.py` con `GET /api/v1/users`, `POST /api/v1/users` y `PATCH /api/v1/users/<id>`, restringidos exclusivamente al rol `admin`, sin devolver jamás `password_hash`.
- Archivos: crear `hootsitp/api/users.py` · crear `tests/test_api_users.py`
- Interfaces: recibe `User`, `db`, `error_response` (`S001-T1`) y `hash_password`, `roles_required` (`S001-T4`); entrega `bp: Blueprint` registrado automáticamente en `/api/v1`.
- Criterios de aceptación:
  - [x] [CA-1] Sin sesión devuelve `401`; con rol `operador` los 3 endpoints devuelven `403` y no crean ni modifican registros.
  - [x] [CA-2] `POST /api/v1/users` valida `name`, `email`, `password` (no vacía, mínimo 8 chars) y `role` (`admin` o `operador`), guarda hash `bcrypt`, devuelve `201` sin `password_hash` y responde `409` si el `email` ya existe.
  - [x] [CA-3] `GET /api/v1/users` devuelve `200` con la lista de usuarios (sin `password_hash`).
  - [x] [CA-4] `PATCH /api/v1/users/<id>` actualiza `name`, `role` (validado) y `active` (baja lógica), responde `404` si no existe y `400` con datos inválidos.
- Pasos:
  - [x] 1. Crear `hootsitp/api/users.py` con `bp = Blueprint("api_users", __name__)` y serializador explícito que excluya `password_hash`.
  - [x] 2. Implementar `GET /users`, `POST /users` y `PATCH /users/<int:user_id>` protegidos con `@roles_required("admin")`.
  - [x] 3. Crear `tests/test_api_users.py` cubriendo CA-1 a CA-4 (incluyendo `401`, `403`, `409` por email duplicado, `400` por rol inválido y ausencia de `password_hash`).
  - [x] 4. Ejecutar `pytest -q` y registrar la evidencia en `.ticket-reporte.md`.
- Verificación: `pytest -q` → todos los tests de `tests/test_api_users.py` y previos en verde (exit 0).

### [S001-T6] API REST de ubicaciones (/api/v1/locations) con baja lógica
- Historia o requisito: RF-002, RF-009, RNF-005
- Cambio: Implementar `hootsitp/api/locations.py` con `GET /api/v1/locations` (filtro `active`), `POST /api/v1/locations` (solo `admin`) y `PATCH /api/v1/locations/<id>` (solo `admin`, baja lógica).
- Archivos: crear `hootsitp/api/locations.py` · crear `tests/test_api_locations.py`
- Interfaces: recibe `Location`, `db`, `error_response` (`S001-T1`) y `login_required`, `roles_required` (`S001-T4`); entrega `bp: Blueprint` registrado automáticamente en `/api/v1`.
- Criterios de aceptación:
  - [x] [CA-1] `GET /api/v1/locations` permite `admin` y `operador` (`401` sin sesión) y acepta filtro opcional `active=true|false` (por defecto devuelve solo activas o todas según query; documentado: si no se pasa `active`, devuelve solo activas).
  - [x] [CA-2] `POST /api/v1/locations` exige `admin` (`403` para `operador`), valida `name` obligatorio, acepta `area` y `description`, devuelve `201` y responde `409` si `name` ya existe.
  - [x] [CA-3] `PATCH /api/v1/locations/<id>` exige `admin`, permite editar `name`, `area`, `description` y `active` (baja lógica), y responde `404` si no existe o `409` si el nuevo `name` duplica otra ubicación.
- Pasos:
  - [x] 1. Crear `hootsitp/api/locations.py` con `bp = Blueprint("api_locations", __name__)`, serializador y validación de parámetros.
  - [x] 2. Implementar `GET /locations`, `POST /locations` y `PATCH /locations/<int:location_id>`.
  - [x] 3. Crear `tests/test_api_locations.py` cubriendo CA-1 a CA-3 (`401`, `403`, `400`, `404`, `409` y filtro `active`).
  - [x] 4. Ejecutar `pytest -q` y registrar la evidencia en `.ticket-reporte.md`.
- Verificación: `pytest -q` → todos los tests de `tests/test_api_locations.py` y previos en verde (exit 0).

### [S001-T7] API REST de categorías base (/api/v1/categories)
- Historia o requisito: RF-002, RF-003, RF-009, RNF-005
- Cambio: Implementar `hootsitp/api/categories.py` con `GET /api/v1/categories` (filtros `kind`, `active`), `POST /api/v1/categories` (solo `admin`, `kind` en `mercancia`/`enser`) y `PATCH /api/v1/categories/<id>` (solo `admin`, `name` y `active`).
- Archivos: crear `hootsitp/api/categories.py` · crear `tests/test_api_categories.py`
- Interfaces: recibe `Category`, `CategoryField`, `db`, `error_response` (`S001-T1`) y `login_required`, `roles_required` (`S001-T4`); entrega `bp: Blueprint` registrado automáticamente en `/api/v1`.
- Criterios de aceptación:
  - [x] [CA-1] `GET /api/v1/categories` permite `admin` y `operador` (`401` sin sesión), filtra por `kind` (`mercancia`/`enser`) y `active` (`true`/`false`), e incluye la lista `fields` de la categoría (vacía en Sprint 001 si no hay campos).
  - [x] [CA-2] `POST /api/v1/categories` exige `admin` (`403` para `operador`), valida `name` no vacío y `kind` en `{"mercancia", "enser"}` (`400` en otro caso), devuelve `201` y responde `409` ante nombre duplicado.
  - [x] [CA-3] `PATCH /api/v1/categories/<id>` exige `admin`, permite editar `name` y `active` (baja lógica), responde `404` si no existe y `409` ante nombre duplicado.
- Pasos:
  - [x] 1. Crear `hootsitp/api/categories.py` con `bp = Blueprint("api_categories", __name__)` y serializador incluyendo `fields`.
  - [x] 2. Implementar `GET /categories`, `POST /categories` y `PATCH /categories/<int:category_id>`.
  - [x] 3. Crear `tests/test_api_categories.py` cubriendo CA-1 a CA-3 (`401`, `403`, `400`, `404`, `409` y filtros `kind`/`active`).
  - [x] 4. Ejecutar `pytest -q` y registrar la evidencia en `.ticket-reporte.md`.
- Verificación: `pytest -q` → todos los tests de `tests/test_api_categories.py` y previos en verde (exit 0).

---

## S001-G3 — Artículos y movimientos de mercancía (flujo vertical)

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S001-T8 | API REST de artículos (/api/v1/items) con filtros, paginación y baja lógica | 3 | S001-T4, S001-T6, S001-T7 | ✅ |
| S001-T9 | Movimientos de mercancía (in/out) transaccionales con bloqueo de fila | 5 | S001-T8 | ✅ |

### [S001-T8] API REST de artículos (/api/v1/items) con filtros, paginación y baja lógica
- Historia o requisito: RF-003, RF-009, RF-010, RF-012, RNF-005
- Cambio: Implementar `hootsitp/api/items.py` con `GET /api/v1/items`, `POST /api/v1/items`, `GET /api/v1/items/<id>` y `PATCH /api/v1/items/<id>`, con filtros (`kind`, `category_id`, `location_id`, `status`, `q`, `active`), paginación (`page`, `page_size`) y baja lógica.
- Archivos: crear `hootsitp/api/items.py` · crear `tests/test_api_items.py`
- Interfaces: recibe `Item`, `Category`, `Location`, `User`, `db`, `error_response` (`S001-T1`) y `login_required` (`S001-T4`); entrega `bp: Blueprint` registrado automáticamente en `/api/v1` y función reutilizable `serialize_item(item: Item) -> dict`.
- Criterios de aceptación:
  - [x] [CA-1] `POST /api/v1/items` valida `name` no vacío, `price >= 0` numérico, `serial_number`, `manufacturer`, `category_id` existente (`404` si no), `location_id` y `responsible_id` opcionales (`404` si no existen), inicializa `stock=0` para `mercancia` y `status="activo"` para `enser`, acepta `attributes` como dict (default `{}`) y devuelve `201`.
  - [x] [CA-2] `GET /api/v1/items` soporta `kind`, `category_id`, `location_id`, `status`, `q` (búsqueda case-insensitive en `name`, `serial_number`, `manufacturer`), `active` (default `true`), `page` (default `1`) y `page_size` (default `25`, máx `100`), y responde `200 {"items": lista, "total": int, "page": int, "page_size": int}`.
  - [x] [CA-3] `PATCH /api/v1/items/<id>` actualiza campos base editables, `attributes` y `active` (baja lógica), sin permitir cambiar `stock` directamente ni borrar físicamente.
  - [x] [CA-4] Un artículo marcado con `active=False` deja de aparecer en `GET /api/v1/items` por defecto, pero sigue accesible por `GET /api/v1/items/<id>` (escenario `ESC-008`).
- Pasos:
  - [x] 1. Crear `hootsitp/api/items.py` con `bp = Blueprint("api_items", __name__)` y `serialize_item(item)`.
  - [x] 2. Implementar `GET /items`, `POST /items`, `GET /items/<int:item_id>` y `PATCH /items/<int:item_id>` con validación de tipos/valores y errores uniformes (`400`, `401`, `404`).
  - [x] 3. Crear `tests/test_api_items.py` cubriendo CA-1 a CA-4 (incluyendo paginación exacta, búsqueda `q`, `400` con `price < 0` o `page_size` inválido, y `ESC-008`).
  - [x] 4. Ejecutar `pytest -q` y registrar la evidencia en `.ticket-reporte.md`.
- Verificación: `pytest -q` → todos los tests de `tests/test_api_items.py` y previos en verde (exit 0).

### [S001-T9] Movimientos de mercancía (in/out) transaccionales con bloqueo de fila
- Historia o requisito: RF-006, RF-007, RNF-002, RNF-005
- Cambio: Crear servicio transaccional `hootsitp/services/movements.py` con bloqueo de fila (`SELECT ... FOR UPDATE` en PostgreSQL) y endpoints `POST /api/v1/items/<id>/movements` y `GET /api/v1/items/<id>/movements` para entradas (`in`) y salidas (`out`) de mercancía con historial cronológico.
- Archivos: crear `hootsitp/services/__init__.py` · crear `hootsitp/services/movements.py` · crear `hootsitp/api/movements.py` · crear `tests/test_api_movements.py`
- Interfaces: recibe `Item`, `Movement`, `Location`, `Category`, `db`, `error_response` (`S001-T1`) y `get_current_user`, `login_required` (`S001-T4`); entrega `register_merchandise_movement(item_id: int, user_id: int, move_type: str, quantity: int, reason: str, location_id: int | None) -> tuple[Movement, Item]` y `bp: Blueprint` registrado automáticamente en `/api/v1`.
- Criterios de aceptación:
  - [x] [CA-1] `POST /api/v1/items/<id>/movements` sobre artículo `mercancia` valida `type` en `{"in", "out"}`, `quantity` entero `> 0` (rechaza floats, bool, `<= 0` con `400`), `reason` no vacío y `location_id` existente si se informa (`404` si no).
  - [x] [CA-2] Entrada `in` con `quantity: 10` seguida de salida `out` con `quantity: 4` deja `stock == 6` y `GET /api/v1/items/<id>/movements` devuelve ambos movimientos paginados (`page`, `page_size`) con usuario, fecha, ubicación y motivo (`ESC-005`).
  - [x] [CA-3] Salida `out` con `quantity > stock` ejecuta rollback, devuelve `409` con error uniforme (`stock_insufficient`), no inserta fila en `movements` y conserva el saldo anterior (`ESC-006`).
  - [x] [CA-4] La consulta del artículo usa `.with_for_update()` dentro de la transacción (`RNF-002`) e incluye test concurrente de `ESC-009` (saltado solo si no existe `TEST_DATABASE_URL` PostgreSQL).
  - [x] [CA-5] Intentar registrar un movimiento de tipo `in`/`out` sobre un artículo de categoría `enser` responde `400`.
- Pasos:
  - [x] 1. Crear `hootsitp/services/__init__.py` y `hootsitp/services/movements.py` con `register_merchandise_movement(...)` usando transacción atómica y `.with_for_update()` sobre `Item`.
  - [x] 2. Crear `hootsitp/api/movements.py` con `bp = Blueprint("api_movements", __name__)` exponiendo `POST /items/<int:item_id>/movements` y `GET /items/<int:item_id>/movements` (paginado cronológico).
  - [x] 3. Crear `tests/test_api_movements.py` cubriendo CA-1 a CA-5 (`ESC-005`, `ESC-006`, rechazo de `quantity` inválida/bool/float, rechazo en `enser`, `ESC-008` conservando historial y test `ESC-009` con dos hilos sobre `TEST_DATABASE_URL`).
  - [x] 4. Ejecutar `pytest -q` y registrar la evidencia en `.ticket-reporte.md`.
- Verificación: `pytest -q` → todos los tests de `tests/test_api_movements.py` y previos en verde (exit 0).


---

### [S001-G90] Defectos

| ID | Ticket | SP | Prioridad | Dependencias | Estado |
|--|--|--|--|--|--|
| S001-BUG1 | D-001: PATCH /items permite editar status y category_id fuera del contrato editable | 2 | Alta | Ninguna | ✅ |

### [S001-BUG1] D-001: PATCH /items permite editar status y category_id fuera del contrato editable
- Historia o requisito: S001-T8
- Cambio: corregir: PATCH /api/v1/items/<id> debe aceptar solo campos base + attributes + active (spec línea 78) y rechazar status/category_id con 400 sin mutar → obtenido 200 y status cambiado a "de_baja" (y category_id cambiando kind de enser a mercancia), permitiendo alterar el ciclo de vida de un enser sin historial (RF-008)
- Archivos: `hootsitp/api/items.py` · `tests/test_sprint001_tester.py`
- Interfaces: Ninguna
- Criterios de aceptación:
  - [x] [CA-1] `tests/test_sprint001_tester.py::test_defect_d001_patch_restricted_to_spec_fields` pasa sin la marca de fallo esperado
- Pasos:
  - [x] 1. Quitar la marca de fallo esperado de `tests/test_sprint001_tester.py::test_defect_d001_patch_restricted_to_spec_fields` y ver que falla
  - [x] 2. Corregir la causa sin cambiar lo que la prueba espera
- Verificación: suite completa → exit 0

## Definition of Done del sprint
- [ ] DOD-1: Todos los tickets del Sprint 001 (S001-T1 a S001-T9) están completados y sus grupos cerrados → revisión de `docs/backlog-sprint001.md`: todos en ✅ y grupos cerrados.
- [ ] DOD-2: La suite completa (`python3 -m pytest -p no:playwright -q`) pasa sin fallos en local (SQLite) y con `TEST_DATABASE_URL` sobre PostgreSQL 16 (`ESC-009` incluido) → ejecución de la suite: exit 0 y evidencia en `docs/resultados-pruebas-sprint001.md`.
- [ ] DOD-3: No existen credenciales hardcodeadas ni rutas de borrado físico por `GET`, y `docs/arquitectura.md` está sincronizado con los componentes implementados → `git grep` sin secretos/rutas de borrado y revisión de `docs/arquitectura.md`.
- [ ] DOD-4: El despliegue en contenedor (`docker compose up -d --build`) arranca saludable con `GET /health` → `200 {"status":"ok"}` → `curl http://127.0.0.1:5000/health` devuelve 200 con `{"status":"ok"}`.
