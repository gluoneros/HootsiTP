# Arquitectura: HootsiTP
Modo: existente · Estado: sincronizado tras S002-T12 (G4 en curso) · Fecha: 2026-12-30

## Resumen
HootsiTP es un monolito modular en Flask + SQLAlchemy sobre PostgreSQL. La aplicación se crea con la factory `create_app()` en `hootsitp/__init__.py`, con modelos relacionales (`User`, `Location`, `Category`, `CategoryField`, `Item`, `Movement`), autenticación/RBAC por sesión, API REST bajo `/api/v1`, vistas web con plantillas Jinja y despliegue Docker con `gunicorn` (`wsgi:app`). El esquema se versiona con Flask-Migrate/Alembic y el arranque Docker aplica migraciones y crea el administrador inicial desde variables de entorno antes de iniciar el servidor.

El Sprint 001 dejó operativa la base (factory, modelos, auth/RBAC, API CRUD y movimientos de mercancía). G1 del Sprint 002 añadió migraciones, bootstrap idempotente del admin, entrypoint Docker y el comando de pruebas PostgreSQL real; G2 incorporó la API de campos dinámicos por categoría, la validación de atributos en artículos y el ciclo de vida de enseres con historial; G3 añadió la base web responsiva, el login redirigido con `next` seguro, el dashboard con filtros/resumen, la gestión web de artículos con atributos dinámicos y la web de movimientos para mercancía y enseres; G4 añadió la administración web de categorías/campos, ubicaciones y usuarios, los índices de búsqueda y la verificación de carga de S002-T13; T12 añadió la suite E2E de escenarios MVP y las guardas estáticas de responsividad. Los módulos del MVP pendientes se referencian en la tabla de componentes con su ticket del Sprint 002.

## Componentes
| Componente | Responsabilidad | Ubicación | Depende de | Marca |
|---|---|---|---|---|
| App factory y configuración | `create_app()`, lectura de `DATABASE_URL`, `SECRET_KEY`, `BCRYPT_LOG_ROUNDS`, `/health`, errores JSON en `/api/*` | `hootsitp/__init__.py`, `hootsitp/config.py`, `hootsitp/extensions.py`, `hootsitp/errors.py` | Flask, SQLAlchemy | [verificado] |
| Modelos de datos | `User`, `Location`, `Category`, `CategoryField`, `Item`, `Movement`, restricciones e índices | `hootsitp/models/` | `hootsitp.extensions.db` | [verificado: tests/test_migrations_bootstrap.py] |
| Migraciones y bootstrap | `Migrate(app, db)`, migración inicial de las 6 tablas, `ensure_bootstrap_admin()` y CLI `bootstrap-admin` | `migrations/`, `hootsitp/cli.py` | Flask-Migrate/Alembic, modelos | [verificado] |
| Autenticación y RBAC | Sesión por cookie, hashing `bcrypt`, `login_required`, `roles_required`, `/login`, `/logout` (web y API) | `hootsitp/auth/`, `hootsitp/web/auth.py`, `hootsitp/api/auth.py`, `templates/login.html` | `User` | [verificado] |
| API REST `/api/v1` | `auth`, `users`, `locations`, `categories`, `items`, `movements`; registro automático por convención | `hootsitp/api/` | auth, modelos, servicios | [verificado] |
| Servicios de negocio | Movimientos de mercancía `in`/`out` y eventos de enser con bloqueo de fila (`with_for_update`), rollback por stock insuficiente y validación de motivo | `hootsitp/services/movements.py` | modelos, `db` | [verificado] |
| Atributos dinámicos | Endpoints de campos por categoría (solo `admin`) y validación al crear/editar artículos, conservación de campos inactivos y claves legacy | `hootsitp/api/categories.py`, `hootsitp/services/attributes.py`, `hootsitp/api/items.py` | modelos, `CategoryField` | [verificado] |
| Ciclo de vida de enseres | Eventos `estado`, `reasignacion`, `baja` e historial en movimientos con usuario, fecha y motivo | `hootsitp/services/movements.py`, `hootsitp/api/movements.py` | modelos, bloqueo de fila | [verificado] |
| Web operativa | Layout responsivo propio, login redirigido a `/` con `next` seguro, dashboard con resumen/filtros/paginación, listado/alta/detalle/edición/baja lógica de artículos con atributos dinámicos y movimientos web de mercancía/enseres con historial | `hootsitp/web/views.py`, `hootsitp/web/items.py`, `hootsitp/web/movements.py`, `hootsitp/services/reports.py`, `templates/base.html`, `templates/dashboard.html`, `templates/items/`, `static/css/app.css` | auth, servicios, modelos | [verificado] |
| Administración web | Gestión web de categorías/campos (T10), ubicaciones y usuarios (T11) solo para `admin`, reutilizando validadores de la API y sin exponer `password_hash` | `hootsitp/web/admin_categories.py`, `hootsitp/web/admin_locations.py`, `hootsitp/web/admin_users.py`, `templates/admin/` | auth/RBAC, modelos | [verificado: tests/test_web_admin_categories.py, tests/test_web_admin_locations_users.py] |
| Contenedores y entrypoint | Imagen Python 3.12 en una etapa, `gunicorn` en `0.0.0.0:5000` con `wsgi:app`; entrypoint ejecuta `db upgrade` + `bootstrap-admin` + `exec "$@"`; PostgreSQL 16 con volumen `pgdata` | `Dockerfile`, `docker-entrypoint.sh`, `docker-compose.yml`, `.env.example`, `wsgi.py` | Flask-Migrate, PostgreSQL | [verificado] |
| Pruebas y verificación | `pytest.ini` sin plugin Playwright, suite SQLite/PostgreSQL efímera (`scripts/test-postgres.sh`), E2E/responsive y carga | `tests/test_mvp_e2e.py`, `tests/test_responsive.py`, `tests/`, `scripts/`, `docs/resultados-*.md` | pytest, Docker | [verificado: 294 SQLite + 294 PostgreSQL, 2 skips locales por entorno] |

## Diagrama
```mermaid
flowchart LR
  U[Usuario / Cliente API] -->|HTML| WEB["Web Flask (/login, /, /items, /admin)"]
  U -->|JSON /api/v1| API["API REST"]
  WEB --> AUTH["Auth y RBAC (sesión bcrypt)"]
  API --> AUTH
  WEB --> SVC["Servicios de negocio"]
  API --> SVC
  SVC --> DB[("PostgreSQL 16 (SQLAlchemy/Alembic)")]
  AUTH --> DB
  DOCKER["docker-entrypoint.sh: flask db upgrade + bootstrap-admin"] --> DB
  DOCKER --> GUNICORN["gunicorn wsgi:app :5000"]
  GUNICORN --> WEB
  GUNICORN --> API
```

## Flujos
1. **Arranque reproducible (`RNF-007`, `ESC-011`)** `[verificado]`:
   - `docker compose up --build -d` espera el healthcheck de PostgreSQL y arranca el contenedor web con `docker-entrypoint.sh`.
   - El entrypoint ejecuta `flask --app wsgi db upgrade` (idempotente), luego `flask --app wsgi bootstrap-admin` y finalmente `exec "$@"` con gunicorn.
   - `bootstrap-admin` lee `ADMIN_EMAIL`, `ADMIN_PASSWORD` y `ADMIN_NAME`; si faltan email/contraseña no crea nada y sale 0; si el email ya existe no modifica ni duplica el usuario. La contraseña debe tener al menos 8 caracteres y se guarda con bcrypt.
2. **Autenticación y permisos (`RF-001`, `RF-002`)** `[verificado]`:
   - El cliente envía credenciales a `POST /login` o `POST /api/v1/auth/login`.
   - `auth/` valida bcrypt contra `users`, comprueba `active` y abre sesión con rol (`admin`/`operador`).
   - Sin sesión: API `/api/v1/*` responde `401` y las vistas web protegidas redirigen a `/login`; el login web redirige a `/` o a un `next` local seguro. Sin rol suficiente: `403`.
3. **Categorías y atributos dinámicos (`RF-003`, `RF-004`, `RF-005`)**:
   - `[verificado]` CRUD de categorías en `/api/v1/categories` con `kind` `mercancia`/`enser` y `active`.
   - `[verificado]` `POST/PATCH /api/v1/categories/<id>/fields` solo `admin` (sin sesión `401`, `operador` `403`), validación de `key` (`^[a-z][a-z0-9_]{0,79}$`), `label`, `type` (`text`, `number`, `date`, `boolean`, `select`), `required`, `options` obligatorias y únicas para `select`, unicidad de `key` por categoría (`409`) y PATCH limitado a `label`/`required`/`options`/`active` sin borrado físico. `GET /api/v1/categories` devuelve todos los campos con su bandera `active`.
   - `[verificado]` `POST/PATCH /api/v1/items` validan `attributes` contra los campos activos de la categoría con `validate_item_attributes`: obligatorios presentes, tipos estrictos (`bool` no es `number`, fechas ISO, opciones válidas) y `400` con `details.field`; al editar se combinan valores entrantes sobre los guardados, se conservan valores de campos inactivos y claves legacy no definidas, y escribir un campo inactivo devuelve `400`. Si `attributes` se omite en PATCH no se revalida ni altera. `GET` devuelve el diccionario completo.
   - `[verificado]` `/admin/categories` (solo `admin`; `operador` recibe `403`) permite crear/editar/desactivar categorías y crear/editar/desactivar campos dinámicos reutilizando `validate_field_payload`/`serialize_field` de la API; las opciones de tipo `select` se editan una por línea, se normalizan (trim, sin vacías ni duplicadas) y los errores de validación (`400`/`409`) se muestran en la página conservando lo introducido. La desactivación conserva el registro y los valores históricos de los artículos.
4. **Movimientos de mercancía (`RF-006`, `RF-007`, `RNF-002`)** `[verificado]`:
   - `operador` o `admin` envía `{type: "in"|"out", quantity, reason, location_id}` a `POST /api/v1/items/<id>/movements`.
   - `register_merchandise_movement` bloquea la fila del artículo con `with_for_update()` y actualiza `stock` en una transacción.
   - Si `type == "out"` y `quantity > stock`, hace rollback y responde `409` sin crear movimiento ni alterar saldo.
   - La baja lógica y el historial usan `active=false`; no existen rutas de borrado físico (`ESC-010`).
5. **Ciclo de vida de enseres (`RF-008`, `RF-009`)** `[verificado]`:
   - `operador` o `admin` envía `{event, reason, ...}` a `POST /api/v1/items/<id>/movements` para artículos de categoría `enser`: `event` en `estado`, `reasignacion` o `baja`; campos desconocidos, `type`/`quantity` o eventos sobre mercancía devuelven `400`.
   - `register_enser_movement` bloquea la fila con `with_for_update()`: `estado` actualiza `status` (`activo`, `desgastado` o `de_baja`) y puede actualizar `location_id`/`responsible_id`; `reasignacion` exige ubicación y/o responsable y rechaza `status`; `baja` fija `status="de_baja"` y `active=false`. Cada evento crea un `Movement` con usuario, fecha, motivo, evento, estado y referencias, y `GET /api/v1/items/<id>/movements` devuelve el historial paginado.
   - `[verificado]` `GET/POST /items/<id>/movements` (cualquier rol autenticado) muestra historial cronológico con usuario/fecha/ubicación/motivo/tipo-cantidad o evento-estado y un formulario adaptado: mercancía (`type`, `quantity`, `reason`, `location_id` obligatoria) y enser (`event`, `status`, `location_id`, `responsible_id`, `reason`). Reutiliza `register_merchandise_movement`/`register_enser_movement`; errores de validación se muestran con `400`, recurso inexistente/inactivo con `404`, stock insuficiente con `409` visible sin crear movimiento, y el POST exitoso redirige con `303` a la misma pantalla. Un ítem inactivo (`baja`) conserva su historial y oculta el formulario.
6. **Interfaz web y dashboard (`RF-010`, `RF-011`, `RNF-006`)**:
   - `[verificado]` `/login`, `POST /logout` y `GET /health`; el login válido redirige a `/` o a un `next` local seguro (empieza por `/` y no por `//` ni `/\`), credenciales inválidas re-renderizan con mensaje visible y sin sesión las vistas protegidas redirigen a `/login`.
   - `[verificado]` Layout `base.html` + `static/css/app.css` propio sin CDN: `viewport`, `box-sizing`, contenedores `max-width`/`width: 100%`, media query móvil y `.table-wrap` con scroll interno. El dashboard `/` usa `build_dashboard_context` (`hootsitp/services/reports.py`) con totales por categoría (artículos activos y stock de mercancía), enseres activos por estado (`activo`/`desgastado`/`de_baja`) y ubicación (incluye `Sin ubicacion`), filtros `kind`/`category_id`/`location_id`/`status`/`q`/`active`, paginación de 25 y `400` visible ante filtros inválidos; los totales no cambian con los filtros.
   - `[verificado]` `/items` lista artículos activos (o inactivos con `active=false`) con filtros/paginación; `/items/new?category_id=<id>` renderiza campos base y solo atributos dinámicos activos por tipo (`text`, `number`, `date`, `boolean`, `select`), valida con `validate_item_attributes` y guarda con stock 0; `/items/<id>` muestra datos, atributos guardados (también históricos de campos inactivos) e historial; `/items/<id>/edit` y `POST /items/<id>` editan campos base/atributos sin permitir `stock`/`status`/`category_id`; `POST /items/<id>/deactivate` hace baja lógica conservando historial.
   - `[verificado]` `/admin/locations` y `/admin/users` (solo `admin`; `operador` recibe `403` y sin sesión redirige a `/login`) listan activos e inactivos. Ubicaciones permite alta y edición de `name`/`area`/`description`/`active` con validación de nombre obligatorio <=120 único (`409` visible); usuarios permite alta con contraseña hasheada (`>=8`), edición de `name`/`role`/`active` y baja lógica, sin exponer ni reingresar `password_hash` y con correo único (`409` visible). Los errores de validación se muestran con `400`/`409` conservando lo introducido.

## Verificación E2E y responsiva
- `tests/test_mvp_e2e.py` recorre ESC-001 a ESC-008, ESC-010 y ESC-011 combinando API y web; ESC-009 se ejecuta en la suite PostgreSQL mediante `scripts/test-postgres.sh`.
- `tests/test_responsive.py` comprueba viewport/layout compartido, CSS fluido y media query móvil para login, dashboard, artículos, movimientos y administración. La inspección visual manual 360/1280 queda registrada en `docs/resultados-pruebas-sprint002.md`.

## Datos
- **Motor:** PostgreSQL 16 (Docker `postgres:16-alpine`, volumen `pgdata`), accedido con SQLAlchemy 2 y `psycopg2-binary`. Las pruebas locales pueden usar SQLite en memoria; la suite PostgreSQL usa un contenedor efímero mediante `bash scripts/test-postgres.sh`.
- **Esquema versionado con Alembic (`migrations/versions/afe3aaeb5bd9_initial_schema.py`, `0002_item_search_indexes.py`):**
  - `users` (`id`, `name`, `email` único con índice, `password_hash`, `role` con check `admin`/`operador`, `active`).
  - `locations` (`id`, `name` único, `area`, `description`, `active`).
  - `categories` (`id`, `name` único, `kind` con check `mercancia`/`enser`, `active`).
  - `category_fields` (`id`, `category_id` FK, `key`, `label`, `type`, `required`, `options` JSON, `active`; único `(category_id, key)`).
  - `items` (`id`, `category_id` FK, `location_id` FK, `responsible_id` FK, `name`, `price`, `serial_number`, `manufacturer`, `description`, `attributes` JSON/JSONB, `stock`, `status`, `active`; índices por FKs; migración `0002_item_search` añade B-tree compuesto `(active, id)` y, en PostgreSQL, GIN trigram `pg_trgm` sobre `name`/`serial_number`/`manufacturer` para las búsquedas de subcadena de `GET /api/v1/items`).
  - `movements` (`id`, `item_id` FK, `user_id` FK, `location_id` FK, `responsible_id` FK, `type`, `event`, `quantity`, `status`, `reason`, `created_at`; índice por `item_id`).
- **Rendimiento (`RNF-001`, S002-T13):** carga verificada con 50.000 artículos, 50 usuarios concurrentes y 1.000 peticiones paginadas: p95 108.3 ms < 500 ms (detalles y comando en `docs/resultados-carga-sprint002.md`; script `scripts/load_test_items.py`).
- **Sensibilidad:** `password_hash` es dato sensible y nunca se expone en respuestas HTML/API ni logs. Las credenciales de `.env` son locales y los ejemplos usan placeholders; no hay secretos versionados en el árbol actual.

## Interfaces
- **Web actual:** `GET/POST /login`, `POST /logout`, `GET /health`, `GET /` (dashboard), `GET /items`, `GET/POST /items/new`, `GET /items/<id>`, `GET/POST /items/<id>/edit` (GET) y `POST /items/<id>` (edición), `POST /items/<id>/deactivate`, `GET/POST /items/<id>/movements`, `GET /admin/categories`, `POST /admin/categories`, `POST /admin/categories/<id>`, `POST /admin/categories/<id>/fields`, `POST /admin/categories/<id>/fields/<field_id>`, `GET/POST /admin/locations`, `POST /admin/locations/<id>`, `GET/POST /admin/users`, `POST /admin/users/<id>` (los `/admin/*` solo `admin`).
- **Web pendiente:** sin rutas pendientes dentro del alcance MVP del Sprint 002.
- **API REST actual:** `/api/v1/auth/login`, `/api/v1/auth/logout`, `/api/v1/users*`, `/api/v1/locations*`, `/api/v1/categories*` (incluye `POST/PATCH /api/v1/categories/<id>/fields`), `/api/v1/items*` (con validación de atributos) y `/api/v1/items/<id>/movements` (`GET` historial paginado; `POST` movimientos de mercancía o eventos de enser).
- **API pendiente:** sin endpoints pendientes dentro del alcance MVP del Sprint 002.
- **Errores:** JSON uniforme en `/api/*`; sin borrado físico por GET (`/delete/*` responde 404/405).

## Límites de confianza
- **Entradas no confiables:** query strings, JSON de `/api/v1/*`, formularios HTML y credenciales.
- **Validación:** activa para auth, usuarios, ubicaciones, categorías, campos dinámicos, atributos de artículos (incluidos tipos y campos inactivos), movimientos de mercancía y eventos de enser; los formularios web escapan datos con Jinja, conservan valores introducidos ante error y reutilizan los servicios de validación. Errores esperados usan códigos `400/401/403/404/409` con mensaje y `details` cuando aplica (por ejemplo `details.field` en atributos y campos).
- **Secretos:** se leen de entorno/`.env` (`DATABASE_URL`, `SECRET_KEY`, `ADMIN_*`, `BCRYPT_LOG_ROUNDS`); `.env.example` contiene placeholders y `docker-compose.yml` no incrusta credenciales. El historial antiguo de `.env` sigue pendiente de confirmación del usuario y está fuera del Sprint 002.

## Decisiones
### ADR-001: Migrar de MySQL a PostgreSQL (aceptada — implementada)
- **Decisión:** PostgreSQL es la única base de datos del sistema; la imagen de Compose es `postgres:16-alpine` con volumen `pgdata` y las pruebas usan `psycopg2`.
- **Consecuencias:** JSONB para atributos dinámicos, bloqueo de fila `FOR UPDATE` robusto y migraciones Alembic. El código legacy conserva wrappers de compatibilidad, pero no define un esquema MySQL.

### ADR-002: Exponer interfaz web HTML + API REST `/api/v1` desde el MVP (aceptada)
- **Decisión:** Separar vistas HTML de la API REST bajo `/api/v1`, compartiendo auth, modelos y servicios de negocio.
- **Consecuencias:** Las reglas de validación y permisos deben reutilizarse entre API y web (helpers de S002-T4/T5/T6).

### ADR-003: Unificar `db` y modelos en una sola instancia (aceptada — implementada en Sprint 001)
- **Decisión:** Patrón factory `create_app()` en `hootsitp/__init__.py`, instancia única `db` en `hootsitp/extensions.py`, modelos en `hootsitp/models/` y wrappers delgados en `app.py`, `index.py`, `utils/db.py` y `models/inventorys.py`.
- **Consecuencias:** Punto de entrada `wsgi:app`, pruebas aisladas por app y una sola metadata de SQLAlchemy para migraciones.

### ADR-004: Atributos dinámicos con `category_fields` + columna JSONB (aceptada — implementada en G2)
- **Decisión:** Esquema lógico en `category_fields` y valores en `items.attributes` (JSON/JSONB), con validación estricta en la capa de aplicación (`hootsitp/services/attributes.py`).
- **Consecuencias:** Evita `ALTER TABLE` y EAV; la validación solo exige campos activos definidos, conserva valores de campos inactivos y claves legacy no definidas, y rechaza escribir campos inactivos.

### ADR-005: Migraciones Alembic y bootstrap idempotente en Docker (aceptada — implementada en G1)
- **Contexto:** El arranque anterior no creaba el esquema ni un admin inicial y prohibía `db.create_all()` en producción.
- **Decisión:** Flask-Migrate/Alembic con una migración inicial versionada; `docker-entrypoint.sh` ejecuta `db upgrade`, `bootstrap-admin` y `exec "$@"`; credenciales de bootstrap vía `ADMIN_EMAIL`/`ADMIN_PASSWORD`/`ADMIN_NAME`.
- **Alternativas:** `db.create_all()` + seed en entrypoint (descartada: sin historial de esquema y contradice la prohibición de `create_all` en producción).
- **Consecuencias:** Arranque reproducible sobre volumen vacío, migraciones repetibles y base para índices de rendimiento (S002-T13: índices de búsqueda añadidos en la migración `0002_item_search`).

### ADR-006: Ciclo de vida de enseres mediante eventos e historial en `movements` (aceptada — implementada en G2)
- **Decisión:** Los eventos `estado`, `reasignacion` y `baja` viven en `POST /api/v1/items/<id>/movements` y en `register_enser_movement`, con bloqueo `FOR UPDATE`; `estado` admite `activo`/`desgastado`/`de_baja` y puede actualizar ubicación/responsable; `reasignacion` exige ubicación y/o responsable y no admite `status`; `baja` fija `status="de_baja"` y `active=false`. Cada evento se registra como `Movement` con usuario, fecha y motivo.
- **Alternativas:** Borrado físico o campos de estado mutados sin historial (descartados: incumplen `RF-009` y auditoría).
- **Consecuencias:** El historial completo se consulta paginado en `GET /api/v1/items/<id>/movements`; la UI web de movimientos de enseres queda para S002-T9.

### ADR-007: Interfaz web server-side con CSS propio y sin CDN obligatorio (aceptada — implementada en G3)
- **Decisión:** Las vistas web son plantillas Jinja que extienden `base.html` y usan `static/css/app.css` servido desde la raíz (`static_folder="../static"` en `create_app`); no requieren CDN ni JavaScript para funcionar. El login redirige a `/` o a un `next` local seguro y las vistas protegidas usan `login_required`.
- **Consecuencias:** La lógica de filtrado/paginación y validación se comparte con la API mediante `services/reports.py` y `services/attributes.py`; todas las rutas `/admin/*` (categorías/campos, ubicaciones y usuarios) están implementadas y protegidas por `roles_required("admin")`.

### ADR-008: Verificación E2E y responsiva como guardas automatizadas (aceptada — implementada en T12)
- **Decisión:** Los escenarios MVP se recorren con el test client en `tests/test_mvp_e2e.py` y la responsividad se protege con comprobaciones estáticas en `tests/test_responsive.py`; la comprobación visual queda separada por depender del navegador disponible.
- **Consecuencias:** La suite detecta regresiones de contrato, permisos y maquetación sin depender de un navegador, pero el cierre visual manual sigue siendo una actividad posterior cuando haya un navegador operativo.

## Dudas
- ¿Qué estrategia de backups/retención de PostgreSQL requiere la empresa? *(Pendiente fuera del MVP).*
- ¿El `SECRET_KEY` del `.env` histórico en commits antiguos correspondía a un entorno real? *(Pendiente de confirmación del usuario; fuera del Sprint 002).*
- ¿Se mantendrá la sesión por cookie para la API a largo plazo o se añadirá token? *(Abierta en `docs/spec.md` §10; el MVP usa cookie de sesión).*
