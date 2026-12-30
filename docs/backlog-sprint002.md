# Backlog — Sprint 002: MVP funcional completo (web, atributos dinámicos, enseres y arranque reproducible)

<!-- mapa:inicio -->
## Mapa de progreso
**0/13 tickets · 0/56 SP**

- S002-G1 `░░░░░░░░` 0/3
- S002-G2 `░░░░░░░░` 0/3
- S002-G3 `░░░░░░░░` 0/3
- S002-G4 `░░░░░░░░` 0/4

**Siguiente acción:** S002-T1 Comando único de pruebas y suite PostgreSQL real (ESC-009) → 1. Crear `pytest.ini` con `[pytest]`, `testpaths = tests` y `addopts = -p no:playwright`; ejecutar `python3 -m pytest -q` para confirmar que el plugin global de Playwright ya no rompe la recolección.
**Bloqueados:** ninguno
<!-- mapa:fin -->

**Proyecto:** HootsiTP
**Tipo de Sprint:** Híbrido (feature + deuda técnica + rendimiento)
**Objetivo:** Completar un MVP funcional de extremo a extremo sobre PostgreSQL: arranque reproducible con migraciones y admin inicial, atributos dinámicos por categoría, ciclo de vida de enseres, interfaz web completa (dashboard, artículos, movimientos y administración), pruebas PostgreSQL reales, verificación responsiva y prueba de carga RNF-001.
**Fechas:** 2026-12-30 → 2027-01-13 (2 semanas, 15 días hábiles)
**Capacidad Planificada:** 56 SP (estimación preliminar; Sprint 001 completó 29 SP planificados + 2 SP de bug)
**Story Points Comprometidos:** 56 SP
**Referencias:** `docs/spec.md` · `docs/arquitectura.md` · `docs/brechas.md` · `docs/postmortem-sprint001.md` · `docs/documentacion-backlog-sprint002.md`
**Comando de pruebas:** `python3 -m pytest -q` · PostgreSQL real: `bash scripts/test-postgres.sh`

---

**Leyenda de Estado:**
- ⬜ : Pendiente (No iniciado)
- ⏳ : En Progreso
- ✅ : Completado
- 🚧 : Bloqueado

**Escala de Estimación (Fibonacci Modificado):** `1` · `2` · `3` · `5` · `8`

**Supuestos:**
- No existe `docs/historias_usuario.md`; se trabaja directamente con requisitos y escenarios de `docs/spec.md` (mismo supuesto que Sprint 001).
- Las decisiones de alcance del Sprint 002 fueron tomadas por el usuario el 2026-12-29 (Opción A: MVP completo en 2 semanas, 56 SP; ver `DEC-01` en la documentación).
- `docs/postmortem-sprint001.md` fue reconstruido desde la documentación, resultados y git del Sprint 001; sus ajustes críticos `A001-1`, `A001-2` y `A001-3` se citan en tickets de este sprint.

---

## S002-G1 — Arranque reproducible, pruebas PostgreSQL y documentación base

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S002-T1 | Comando único de pruebas y suite PostgreSQL real (ESC-009) | 3 | — | ⬜ |
| S002-T2 | Migraciones Alembic/Flask-Migrate y bootstrap idempotente del admin en Docker | 5 | S002-T1 | ⬜ |
| S002-T3 | Sincronizar arquitectura, README y empaquetado (pyproject, hootsip.dockerfile) | 2 | S002-T1, S002-T2 | ⬜ |

**Criterios de Aceptación del Grupo:**
- [ ] `python3 -m pytest -q` funciona sin variables de entorno especiales y `bash scripts/test-postgres.sh` ejecuta la suite completa sobre PostgreSQL real con `ESC-009` sin omitir.
- [ ] Sobre un volumen PostgreSQL vacío, `docker compose up --build -d` aplica migraciones, crea el admin inicial desde variables de entorno y la app responde `/health` `200` sin pasos manuales.
- [ ] `docs/arquitectura.md`, `README.md` y `pyproject.toml` reflejan el estado real del repositorio y `hootsip.dockerfile` ya no existe.

### [S002-T1] Comando único de pruebas y suite PostgreSQL real (ESC-009)
- Historia o requisito: RNF-002, A001-1, A001-7, A001-8
- Cambio: Configurar pytest para desactivar el plugin global `playwright` sin variables externas; añadir un script de un solo comando que levanta PostgreSQL 16 efímero, exporta `TEST_DATABASE_URL`, ejecuta la suite completa, propaga el código de salida y limpia el contenedor; documentar ambos comandos en `README.md`.
- Archivos: crear `pytest.ini` · crear `scripts/test-postgres.sh` · crear `tests/test_test_tooling.py` · modificar `README.md`
- Interfaces: recibe el `conftest.py` existente que lee `TEST_DATABASE_URL`; entrega `python3 -m pytest -q` como comando único y `bash scripts/test-postgres.sh` como entrypoint de suite PostgreSQL.
- Criterios de aceptación:
  - [ ] [CA-1] `pytest.ini` define `testpaths = tests` y `addopts = -p no:playwright` de modo que `python3 -m pytest -q` recolecta y ejecuta la suite sin `PYTEST_DISABLE_PLUGIN_AUTOLOAD` ni otros flags manuales.
  - [ ] [CA-2] `scripts/test-postgres.sh` levanta un contenedor `postgres:16-alpine` efímero con credenciales solo de prueba, espera con `pg_isready`, exporta `TEST_DATABASE_URL` apuntando a ese PostgreSQL, ejecuta `python3 -m pytest -q`, limpia el contenedor/temporales con `trap` incluso si falla y devuelve el código de salida de pytest.
  - [ ] [CA-3] Con `TEST_DATABASE_URL` de PostgreSQL, `test_concurrent_withdrawals_serialize_on_postgres` de `ESC-009` se ejecuta (no se omite) y la suite termina con 0 skipped.
  - [ ] [CA-4] `README.md` documenta el comando local (`python3 -m pytest -q`) y el de PostgreSQL (`bash scripts/test-postgres.sh`), sin mencionar `PYTEST_DISABLE_PLUGIN_AUTOLOAD` como requisito.
- Pasos:
  - [ ] 1. Crear `pytest.ini` con `[pytest]`, `testpaths = tests` y `addopts = -p no:playwright`; ejecutar `python3 -m pytest -q` para confirmar que el plugin global de Playwright ya no rompe la recolección.
  - [ ] 2. Crear `scripts/test-postgres.sh` ejecutable (`chmod +x`) con `set -euo pipefail`, `trap` de limpieza, arranque de `postgres:16-alpine` en un puerto local libre, espera activa con `pg_isready`, export de `TEST_DATABASE_URL=postgresql+psycopg2://postgres:test@127.0.0.1:<puerto>/postgres` y ejecución de `python3 -m pytest -q`.
  - [ ] 3. Crear `tests/test_test_tooling.py` verificando que `pytest.ini` desactiva `playwright` y que el script contiene `trap`, `pg_isready`, `TEST_DATABASE_URL` y `python3 -m pytest -q`.
  - [ ] 4. Actualizar la sección de pruebas de `README.md` y ejecutar `python3 -m pytest -q` y `bash scripts/test-postgres.sh`; registrar la evidencia (incluido el test de `ESC-009` ejecutado) en la documentación.
- Verificación: `python3 -m pytest -q` → exit 0 sin variables especiales; `bash scripts/test-postgres.sh` → exit 0 con 0 skipped y `test_concurrent_withdrawals_serialize_on_postgres` ejecutado.

### [S002-T2] Migraciones Alembic/Flask-Migrate y bootstrap idempotente del admin en Docker
- Historia o requisito: RF-013, RNF-007, ESC-011, A001-2
- Cambio: Integrar Flask-Migrate/Alembic en `create_app`, generar la migración inicial de todas las tablas e índices del modelo, añadir un comando CLI de bootstrap idempotente del admin inicial desde variables de entorno y un entrypoint Docker que aplica `flask db upgrade` antes de arrancar gunicorn; actualizar Compose y `.env.example` sin secretos hardcodeados.
- Archivos: modificar `requirements.txt` · modificar `hootsitp/__init__.py` · crear `hootsitp/cli.py` · crear `migrations/` (entorno y migración inicial) · crear `docker-entrypoint.sh` · modificar `Dockerfile` · modificar `docker-compose.yml` · modificar `.env.example` · crear `tests/test_migrations_bootstrap.py` · modificar `docs/arquitectura.md`
- Interfaces: recibe `create_app`, modelos de `hootsitp/models/`, `db` y `Config`; entrega `Migrate(app, db)` registrado en la factory, comando `flask --app wsgi bootstrap-admin` y `ensure_bootstrap_admin() -> bool` en `hootsitp/cli.py`; el entrypoint Docker ejecuta `flask --app wsgi db upgrade`, `flask --app wsgi bootstrap-admin` y `exec "$@"`.
- Criterios de aceptación:
  - [ ] [CA-1] `flask --app wsgi db upgrade` crea desde cero en PostgreSQL las tablas `users`, `locations`, `categories`, `category_fields`, `items` y `movements` con sus restricciones e índices equivalentes a los modelos; repetir `upgrade` no falla y no usa `db.create_all` en código de producción.
  - [ ] [CA-2] `flask --app wsgi bootstrap-admin` lee `ADMIN_EMAIL`, `ADMIN_PASSWORD` y `ADMIN_NAME` (default `Administrador`): si faltan email o contraseña termina con exit 0 sin crear nada y sin registrar secretos; si no existe el usuario crea un `admin` activo con hash bcrypt y contraseña de al menos 8 caracteres; si el email ya existe no duplica, no modifica el usuario y termina con exit 0.
  - [ ] [CA-3] `docker compose up --build -d` sobre volumen `pgdata` vacío aplica migraciones, ejecuta bootstrap y deja la app saludable; `GET /health` devuelve `200`, el login API y web con el admin de bootstrap funciona y un segundo arranque no crea usuarios duplicados (`ESC-011`).
  - [ ] [CA-4] `.env.example` documenta `ADMIN_EMAIL`, `ADMIN_PASSWORD` (placeholder no real, longitud >= 8) y `ADMIN_NAME`; `docker-compose.yml` los pasa al servicio web con defaults vacíos, sin credenciales hardcodeadas; `Dockerfile` mantiene una sola etapa Python, `gunicorn` en `0.0.0.0:5000` con `wsgi:app`, e integra el entrypoint sin `debug=True`.
  - [ ] [CA-5] Las pruebas existentes de configuración (`tests/test_config_files.py`, `tests/test_sprint001_tester.py`) siguen pasando; las nuevas pruebas cubren CA-1/CA-2 en SQLite/CLI y la configuración del entrypoint sin requerir Docker daemon.
- Pasos:
  - [ ] 1. Añadir `Flask-Migrate` a `requirements.txt` (versión 4.x compatible con Flask 3.1/SQLAlchemy 2.0, fijada tras instalación) y registrar `Migrate(app, db)` en `hootsitp/__init__.py` sin llamar a `db.create_all()`.
  - [ ] 2. Inicializar/crear `migrations/` con la migración inicial que replica los 6 modelos y sus índices; verificar `flask --app wsgi db upgrade` contra el PostgreSQL de `scripts/test-postgres.sh` o Docker.
  - [ ] 3. Crear `hootsitp/cli.py` con `ensure_bootstrap_admin()` y el comando CLI `bootstrap-admin`; probar creación, repetición, credenciales incompletas y contraseña corta en `tests/test_migrations_bootstrap.py`.
  - [ ] 4. Crear `docker-entrypoint.sh` (con `set -e`, espera opcional a PostgreSQL y `exec "$@"`), modificar `Dockerfile`, `docker-compose.yml` y `.env.example`; actualizar `docs/arquitectura.md` con migraciones, entrypoint y variables de bootstrap.
  - [ ] 5. Ejecutar `python3 -m pytest -q` y verificar el arranque real con volumen vacío (`docker compose down -v && docker compose up --build -d`, login API/web, segundo arranque); registrar evidencia.
- Verificación: `python3 -m pytest -q` → exit 0; `docker compose down -v && docker compose up --build -d` → `/health` 200, login API/web 200 con admin de bootstrap y segundo `docker compose up -d` sin duplicar el usuario.

### [S002-T3] Sincronizar arquitectura, README y empaquetado (pyproject, hootsip.dockerfile)
- Historia o requisito: A001-4, deuda técnica `hootsip.dockerfile` y `pyproject.toml`
- Cambio: Actualizar `docs/arquitectura.md` al estado real tras G1 (componentes verificados, migraciones/bootstrap, PostgreSQL, flujos y pendientes de S002 referenciados por ticket), reescribir `README.md` para PostgreSQL/Docker/migraciones/pruebas y corregir `pyproject.toml` (`requires-python` y dependencias de ejecución alineadas con `requirements.txt`); eliminar `hootsip.dockerfile`.
- Archivos: modificar `docs/arquitectura.md` · modificar `README.md` · modificar `pyproject.toml` · eliminar `hootsip.dockerfile` · crear `tests/test_docs_packaging.py`
- Interfaces: Ninguna.
- Criterios de aceptación:
  - [ ] [CA-1] `pyproject.toml` declara `requires-python = ">=3.12"` y lista en `dependencies` los nombres de las dependencias de ejecución de `requirements.txt` (excluyendo `pytest`), sin `requires-python = ">=3.14"` ni `dependencies = []`.
  - [ ] [CA-2] `hootsip.dockerfile` no existe y ningún test/documento de instalación lo referencia; `README.md` no menciona `MYSQL_*`, `python app.py` ni `MYSQL_PORT`, y explica `.env`, `docker compose up --build`, migraciones/bootstrap y pruebas.
  - [ ] [CA-3] `docs/arquitectura.md` ya no describe el prototipo MySQL/SQLAlchemy duplicado como estado actual; documenta la arquitectura real (factory, modelos, auth/RBAC, API, PostgreSQL, migraciones, entrypoint, web `/login` y pendientes del Sprint 002 enlazados a tickets).
  - [ ] [CA-4] `tests/test_docs_packaging.py` verifica CA-1, CA-2 y la ausencia de contradicciones clave (`mysqlclient`, `MYSQL_ROOT_PASSWORD`, `requires-python = ">=3.14"`).
- Pasos:
  - [ ] 1. Corregir `pyproject.toml` y eliminar `hootsip.dockerfile`; comprobar con `git grep` que no quedan referencias.
  - [ ] 2. Reescribir `README.md` con requisitos, variables de `.env`, arranque Docker, migraciones/bootstrap, pruebas local/PostgreSQL y estructura del proyecto.
  - [ ] 3. Actualizar `docs/arquitectura.md` (resumen, componentes, flujos, datos, interfaces, límites de confianza, decisiones y dudas) al estado real y marcar solo lo que sigue pendiente con su ticket de S002.
  - [ ] 4. Crear `tests/test_docs_packaging.py`, ejecutar `python3 -m pytest -q` y registrar evidencia.
- Verificación: `python3 -m pytest -q` → exit 0 incluyendo `tests/test_docs_packaging.py`; revisión de `docs/arquitectura.md` y `README.md` sin referencias obsoletas a MySQL o `hootsip.dockerfile`.

---

## S002-G2 — Atributos dinámicos y ciclo de vida de enseres (API + reglas)

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S002-T4 | API de campos dinámicos por categoría (POST/PATCH fields) | 3 | S002-T2 | ⬜ |
| S002-T5 | Validación de atributos dinámicos en artículos (alta/edición, conservación de inactivos) | 5 | S002-T4 | ⬜ |
| S002-T6 | Ciclo de vida de enseres con eventos e historial (API) | 5 | S002-T2 | ⬜ |

**Criterios de Aceptación del Grupo:**
- [ ] `ESC-003` y `ESC-004` pasan por API: los 5 tipos de campo validan valores, los requeridos faltantes o inválidos devuelven `400` y desactivar un campo conserva los valores previos.
- [ ] `ESC-007` pasa por API: un evento de estado y reasignación actualiza el enser y queda en el historial con usuario, fecha y motivo.
- [ ] Los nuevos endpoints exigen sesión (`401`/redirección) y respetan rol `admin` para definiciones de campos (`403` para `operador`), con errores JSON uniformes.

### [S002-T4] API de campos dinámicos por categoría (POST/PATCH fields)
- Historia o requisito: RF-004, RF-005, ESC-003, RNF-005, A001-6
- Cambio: Implementar `POST /api/v1/categories/<id>/fields` y `PATCH /api/v1/categories/<id>/fields/<field_id>` solo para `admin`, con validación de metadatos (`key`, `label`, `type`, `required`, `options`, `active`), unicidad de `key` por categoría y desactivación lógica sin borrado físico.
- Archivos: modificar `hootsitp/api/categories.py` · crear `tests/test_api_category_fields.py` · modificar `docs/arquitectura.md`
- Interfaces: recibe `Category`, `CategoryField`, `db`, `roles_required`, `error_response` y `_serialize_field` existentes; entrega endpoints de campos y helpers `validate_field_payload(data: dict, *, creating: bool) -> tuple[dict | None, Response | None]` y `serialize_field(field: CategoryField) -> dict` reutilizables por la web de administración.
- TDD: sí
- Criterios de aceptación:
  - [ ] [CA-1] `POST /api/v1/categories/<id>/fields` sin sesión devuelve `401`; con `operador` devuelve `403` sin crear registros; con `admin` y categoría inexistente devuelve `404`; con datos válidos devuelve `201` con `{id, key, label, type, required, options, active}`.
  - [ ] [CA-2] La validación de creación exige: `key` string que cumpla `^[a-z][a-z0-9_]{0,79}$`; `label` string no vacío de hasta 120 caracteres; `type` en `{text, number, date, boolean, select}`; `required` boolean opcional (default `false`); `options` obligatorio para `select` como lista no vacía de strings no vacíos únicos y rechazado (`400`) para los demás tipos (se normaliza a `null`); campos desconocidos o tipos incorrectos devuelven `400` con `details.field`.
  - [ ] [CA-3] Una `key` duplicada en la misma categoría devuelve `409`; la misma `key` en otra categoría se permite; el error de integridad concurrente también se traduce a `409`.
  - [ ] [CA-4] `PATCH /api/v1/categories/<id>/fields/<field_id>` solo admin: permite `label`, `required`, `options`, `active`; rechaza con `400` intentar cambiar `key`, `type`, `category_id` o campos desconocidos; devuelve `404` si la categoría o el campo no existen o el campo no pertenece a la categoría; `active: false` conserva el registro y los valores guardados (no borra físicamente).
  - [ ] [CA-5] `GET /api/v1/categories` sigue devolviendo todos los campos de cada categoría (activos e inactivos) con su bandera `active`, y la suite previa de categorías sigue en verde.
- Pasos:
  - [ ] 1. Añadir en `hootsitp/api/categories.py` el validador de campos y los serializadores públicos; definir reglas exactas de `key`, `label`, `type`, `required` y `options`.
  - [ ] 2. Implementar `POST /categories/<int:category_id>/fields` y `PATCH /categories/<int:category_id>/fields/<int:field_id>` con `@roles_required("admin")`, manejo de `IntegrityError` y respuestas JSON uniformes.
  - [ ] 3. Crear `tests/test_api_category_fields.py` cubriendo CA-1 a CA-5 (401/403/404/400/409, los 5 tipos, opciones inválidas, desactivación que conserva registro y categoría cruzada).
  - [ ] 4. Actualizar `docs/arquitectura.md` (endpoints de campos y validación) y ejecutar `python3 -m pytest tests/test_api_category_fields.py tests/test_api_categories.py -q` y la suite completa.
- Verificación: `python3 -m pytest tests/test_api_category_fields.py tests/test_api_categories.py -q` → exit 0; `python3 -m pytest -q` → exit 0.

### [S002-T5] Validación de atributos dinámicos en artículos (alta/edición, conservación de inactivos)
- Historia o requisito: RF-004, RF-005, ESC-003, ESC-004, A001-6
- Cambio: Crear un servicio de atributos dinámicos que valide y combine valores según los `CategoryField` de la categoría (5 tipos, requeridos, opcionales, activos/inactivos) y integrarlo en `POST /api/v1/items` y `PATCH /api/v1/items/<id>` sin perder valores históricos de campos desactivados ni romper atributos legacy existentes.
- Archivos: crear `hootsitp/services/attributes.py` · modificar `hootsitp/api/items.py` · crear `tests/test_item_attributes.py` · modificar `docs/arquitectura.md`
- Interfaces: recibe `Category`, `CategoryField`, `Item`, `db`, `error_response`; entrega `class AttributeValidationError(ValueError)` con atributo `field`, `validate_field_value(field: CategoryField, value: object) -> object` y `validate_item_attributes(category: Category, incoming: dict | None, *, existing: dict | None = None) -> dict`.
- TDD: sí
- Criterios de aceptación:
  - [ ] [CA-1] En creación (`existing=None`), `attributes` debe ser dict; para cada campo activo requerido de la categoría debe estar presente y ser válido; si falta o es inválido se devuelve `400` con `{"error": {"code", "message", "details": {"field": "<key>"}}}` y no se crea el artículo (`ESC-003`).
  - [ ] [CA-2] Validación por tipo para campos activos definidos: `text` string (si `required`, no vacío tras `strip`); `number` entero o decimal finito distinto de `bool`; `date` string ISO `YYYY-MM-DD` válida; `boolean` booleano; `select` valor perteneciente a `options`. Opcionales ausentes o `null` se aceptan; `null` explícito se guarda como `null`.
  - [ ] [CA-3] En edición con `attributes`, el servicio combina los valores entrantes sobre los almacenados: conserva las claves de campos inactivos aunque no se envíen (`ESC-004`), valida el resultado contra los campos activos (requeridos y tipos) y rechaza con `400` intentar escribir un campo definido inactivo; si no se envía `attributes`, no revalida ni altera los atributos.
  - [ ] [CA-4] Las claves que no corresponden a ningún `CategoryField` de la categoría se conservan y aceptan sin validar (compatibilidad con atributos legacy de Sprint 001, p. ej. `attributes={"color": "azul"}`), documentado en la ficha y en `docs/arquitectura.md`.
  - [ ] [CA-5] `GET /api/v1/items` y `GET /api/v1/items/<id>` devuelven el diccionario `attributes` completo con los valores de campos inactivos; crear un artículo en categoría sin campos o solo con campos opcionales sigue funcionando con `attributes={}` o parcial.
- Pasos:
  - [ ] 1. Crear `hootsitp/services/attributes.py` con `AttributeValidationError`, `validate_field_value` y `validate_item_attributes`; escribir primero en `tests/test_item_attributes.py` los casos por tipo, requeridos, fechas inválidas, `bool` como number y select fuera de opciones.
  - [ ] 2. Integrar el servicio en `_validate_payload`/`create_item`/`update_item` de `hootsitp/api/items.py`, mapeando `AttributeValidationError` a `400` uniforme con `details.field`; mantener intactos los campos editables permitidos (`D001`) y la baja lógica.
  - [ ] 3. Añadir pruebas de `ESC-003` (field `ram_gb` number required), `ESC-004` (campo desactivado no se borra del item y sigue visible en GET), preservación de claves legacy y conflicto con campo inactivo.
  - [ ] 4. Actualizar `docs/arquitectura.md` (servicios de catálogo/atributos, flujo de validación) y ejecutar `python3 -m pytest tests/test_item_attributes.py tests/test_api_items.py -q` y la suite completa.
- Verificación: `python3 -m pytest tests/test_item_attributes.py tests/test_api_items.py -q` → exit 0 (incluye `ESC-003` y `ESC-004`); `python3 -m pytest -q` → exit 0.

### [S002-T6] Ciclo de vida de enseres con eventos e historial (API)
- Historia o requisito: RF-008, RF-009, ESC-007, RNF-002, A001-6
- Cambio: Ampliar el servicio y la API de movimientos para que los artículos de categoría `enser` registren eventos `estado`, `reasignacion` y `baja` de forma transaccional con bloqueo de fila, actualizando estado/ubicación/responsable y guardando cada cambio en el historial con usuario, fecha y motivo.
- Archivos: modificar `hootsitp/services/movements.py` · modificar `hootsitp/api/movements.py` · crear `tests/test_enser_lifecycle.py` · modificar `docs/arquitectura.md`
- Interfaces: recibe `Item`, `Movement`, `Location`, `User`, `Category`, `db`; entrega `register_enser_movement(item_id: int, user_id: int, event: str, *, status: str | None = None, location_id: int | None = None, responsible_id: int | None = None, reason: str) -> tuple[Movement, Item]` y amplía el serializador de movimientos con `event`, `status`, `responsible_id` y `responsible`.
- TDD: sí
- Criterios de aceptación:
  - [ ] [CA-1] En `POST /api/v1/items/<id>/movements` sobre `enser` se acepta exactamente `{event, status?, location_id?, responsible_id?, reason}`: `event` en `{estado, reasignacion, baja}`, `reason` string no vacío; campos desconocidos o `type`/`quantity` en un enser devuelven `400`; un `event` en mercancía también devuelve `400`; sin sesión `401`; ítem inexistente `404`; ambos roles `admin` y `operador` permitidos.
  - [ ] [CA-2] Evento `estado`: exige `status` en `{activo, desgastado, de_baja}`; puede incluir `location_id` y/o `responsible_id` para aplicarlos en el mismo evento; actualiza el ítem y el movimiento guarda `event="estado"`, `status`, referencias y motivo (`ESC-007`: `desgastado` + `Taller` + `Falla de bisagra` en un solo POST).
  - [ ] [CA-3] Evento `reasignacion`: exige al menos uno de `location_id` o `responsible_id`; valida que existan (`404` si no) y actualiza solo las referencias enviadas; rechaza `status` en este evento con `400`; el estado del enser no cambia y el movimiento guarda el evento y las referencias resultantes.
  - [ ] [CA-4] Evento `baja`: fija `status="de_baja"` y `active=False` (baja lógica conservando historial); el ítem deja de aparecer en `GET /api/v1/items` por defecto pero sigue accesible por `GET /api/v1/items/<id>`; el movimiento registra `event="baja"`, `status="de_baja"` y el motivo.
  - [ ] [CA-5] `GET /api/v1/items/<id>/movements` devuelve los eventos de enser en orden cronológico con `event`, `status`, `location`, `responsible`, `reason`, `user` y `created_at`; la escritura usa `.with_for_update()` y transacción atómica (sin persistir el movimiento si falla la validación), y la respuesta `201` incluye `movement` y el estado/refs resultantes (`status`, `location_id`, `responsible_id`, `active`).
- Pasos:
  - [ ] 1. En `hootsitp/services/movements.py` añadir validación de eventos de enser y `register_enser_movement` con consulta bloqueada `.with_for_update()`/`populate_existing()`, validación de referencias y commit único.
  - [ ] 2. En `hootsitp/api/movements.py` bifurcar por `item.category.kind`, validar el sobre JSON del enser, serializar `event`/`status`/`responsible` y devolver el resultado del enser sin romper el contrato de mercancía.
  - [ ] 3. Crear `tests/test_enser_lifecycle.py` con `ESC-007` (un solo evento), reasignación, baja lógica con historial, errores 400/401/404, ambos roles y comprobación de rollback sin movimiento.
  - [ ] 4. Actualizar `docs/arquitectura.md` y ejecutar `python3 -m pytest tests/test_enser_lifecycle.py tests/test_api_movements.py -q` y la suite completa.
- Verificación: `python3 -m pytest tests/test_enser_lifecycle.py tests/test_api_movements.py -q` → exit 0 (incluye `ESC-007`); `python3 -m pytest -q` → exit 0.

---

## S002-G3 — Interfaz web operativa, movimientos y dashboard

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S002-T7 | Base web responsiva, sesión web y dashboard `/` con filtros y resumen (RF-011) | 5 | S002-T3 | ⬜ |
| S002-T8 | Web de artículos: listado, alta, detalle, edición y baja lógica con atributos dinámicos | 8 | S002-T5, S002-T7 | ⬜ |
| S002-T9 | Web de movimientos: mercancía y enseres con errores visibles | 5 | S002-T6, S002-T8 | ⬜ |

**Criterios de Aceptación del Grupo:**
- [ ] Un usuario sin sesión que abre cualquier pantalla web protegida es redirigido a `/login`, y tras iniciar sesión llega a `/`.
- [ ] El dashboard `/` muestra totales por categoría, estado y ubicación que coinciden con la base de datos, con filtros y paginación funcionales.
- [ ] Los flujos web de `ESC-003`, `ESC-004`, `ESC-005`, `ESC-006`, `ESC-007` y `ESC-008` se completan desde el navegador con mensajes visibles y sin desbordamiento horizontal a 360px/1280px.

### [S002-T7] Base web responsiva, sesión web y dashboard `/` con filtros y resumen (RF-011)
- Historia o requisito: RF-001, RF-009, RF-010, RF-011, RNF-006, ESC-001, ESC-008
- Cambio: Crear el layout web base con CSS propio responsivo, registrar el blueprint de vistas web, redirigir el login web a `/` (con `next` local seguro), añadir logout desde la navegación y construir el dashboard `/` con resumen de inventario (totales por categoría y conteo de enseres por estado/ubicación) y listado filtrado/paginado de artículos activos.
- Archivos: crear `hootsitp/services/reports.py` · crear `hootsitp/web/views.py` · modificar `hootsitp/web/__init__.py` · modificar `hootsitp/web/auth.py` · crear `templates/base.html` · crear `templates/dashboard.html` · modificar `templates/login.html` · crear `static/css/app.css` · crear `tests/test_web_dashboard.py` · modificar `docs/arquitectura.md`
- Interfaces: recibe `db`, `Item`, `Category`, `Location`, `login_required`, `get_current_user`, y el filtrado/paginación existentes; entrega rutas `GET /` y `GET/POST /login`, `POST /logout`, y `build_dashboard_context(args: dict) -> dict` en `hootsitp/services/reports.py`.
- TDD: sí
- Criterios de aceptación:
  - [ ] [CA-1] Sin sesión, `GET /`, `/items`, `/items/new`, `/items/1`, `/items/1/movements` y `/admin/*` responden `302` a `/login` (API `/api/v1/items` sigue `401`, `ESC-001`); el login web válido redirige a `/` o a un `next` local seguro (ruta que empieza por `/` y no `//`), credenciales inválidas re-renderizan con mensaje "inválidos", y `POST /logout` limpia la sesión y redirige a `/login`; el login conserva `viewport`, `max-width` y `width: 100%` exigidos por tests previos.
  - [ ] [CA-2] `build_dashboard_context` calcula: totales por categoría (`name`, `kind`, nº de artículos activos y suma de `stock` de mercancía), conteo de enseres activos agrupados por estado (`activo`, `desgastado`, `de_baja`) y por ubicación (incluye `Sin ubicación` para nulos), y listado de artículos activos filtrado por `kind`, `category_id`, `location_id`, `status`, `q` (búsqueda en `name`/`serial_number`/`manufacturer`) y `active` (default `true`), paginado de 25 con `total`, `page`, `page_size`; valores inválidos de filtro devuelven `400` visible.
  - [ ] [CA-3] El dashboard renderiza el resumen y el listado con enlaces de paginación que conservan los filtros, escapa el contenido de usuario (Jinja autoescape) y distingue `mercancia`/`enser`; los filtros aplicados no alteran los totales globales del resumen.
  - [ ] [CA-4] `base.html` y `static/css/app.css` son responsivos sin CDN obligatorio: `viewport`, `box-sizing: border-box`, contenedores `max-width`/`width: 100%`, media query para móvil, tablas con desplazamiento interno controlado y navegación que se adapta a 360px y 1280px sin desbordamiento horizontal de la página.
  - [ ] [CA-5] Las pruebas de `tests/test_auth.py` y `tests/test_sprint001_tester.py` de login/logout siguen pasando; `tests/test_web_dashboard.py` cubre redirecciones, login/logout, resumen con datos reales, filtros, paginación, `ESC-001` y `400`.
- Pasos:
  - [ ] 1. Crear `hootsitp/services/reports.py` con las consultas de resumen y filtrado reutilizando la consulta de `items.py`; escribir pruebas de agregados y filtros en `tests/test_web_dashboard.py`.
  - [ ] 2. Crear `templates/base.html`, `templates/dashboard.html` y `static/css/app.css` con layout responsivo y navegación (dashboard, artículos, admin si es admin, usuario y logout).
  - [ ] 3. Crear `hootsitp/web/views.py` y registrar el blueprint en `hootsitp/web/__init__.py`; actualizar `hootsitp/web/auth.py` para redirigir a `/` con `next` seguro y `templates/login.html` para conservar el estilo/atributos existentes.
  - [ ] 4. Completar `tests/test_web_dashboard.py` (302 sin sesión, login válido/ inválido, resumen exacto, filtros/paginación, 400) y actualizar `docs/arquitectura.md`.
  - [ ] 5. Ejecutar `python3 -m pytest tests/test_web_dashboard.py tests/test_auth.py -q` y la suite completa; registrar evidencia.
- Verificación: `python3 -m pytest tests/test_web_dashboard.py tests/test_auth.py -q` → exit 0; `python3 -m pytest -q` → exit 0; comprobación visual de `/` y `/login` a 360px/1280px sin scroll horizontal.

### [S002-T8] Web de artículos: listado, alta, detalle, edición y baja lógica con atributos dinámicos
- Historia o requisito: RF-003, RF-004, RF-005, RF-009, RF-010, RF-012, RNF-006, ESC-003, ESC-004, ESC-008, A001-3
- Cambio: Implementar las pantallas `/items`, `/items/new`, `/items/<id>` con alta, edición y baja lógica (`POST`, sin borrado físico), formularios que renderizan solo atributos dinámicos activos de la categoría para los 5 tipos, detalle que muestra también atributos históricos de campos inactivos e historial de movimientos, y validaciones/errores visibles reutilizando el servicio de atributos.
- Archivos: crear `hootsitp/web/items.py` · crear `templates/items/list.html` · crear `templates/items/form.html` · crear `templates/items/detail.html` · modificar `hootsitp/web/__init__.py` · crear `tests/test_web_items.py` · modificar `docs/arquitectura.md`
- Interfaces: recibe `db`, `Item`, `Category`, `Location`, `User`, `Movement`, `login_required`, `get_current_user`, `validate_item_attributes` (S002-T5) y `serialize_item` (S002-T8 no requiere API); entrega rutas `GET /items`, `GET/POST /items/new`, `GET /items/<int:item_id>`, `POST /items/<int:item_id>` y `POST /items/<int:item_id>/deactivate`.
- Criterios de aceptación:
  - [ ] [CA-1] `GET /items` requiere sesión (302 a login si no), lista artículos activos por defecto (opcional `active=false` para ver inactivos), soporta `kind`, `category_id`, `location_id`, `status`, `q`, `page` y `page_size=25`, muestra total y paginación conservando filtros, y marca los artículos inactivos cuando se consultan; filtros inválidos devuelven `400`.
  - [ ] [CA-2] `GET /items/new` muestra los campos base (`name`, `price`, `serial_number`, `manufacturer`, `description`, `category_id`, `location_id`, `responsible_id`) y, si se elige una categoría (`?category_id=<id>` o selector), renderiza inputs para los atributos dinámicos activos de esa categoría: `text` (texto), `number` (number paso decimal), `date` (date), `boolean` (checkbox) y `select` (select con `options`); los campos inactivos no aparecen en el formulario (`ESC-004`) y los requeridos llevan `required`; `POST /items/new` crea el artículo reutilizando las validaciones de API (`400` con mensaje visible y valores conservados si falla; `201`/redirección al detalle si crea; stock 0, enser `status=activo`).
  - [ ] [CA-3] `GET /items/<id>` muestra datos base, categoría, ubicación, responsable, stock/estado, `active`, todos los atributos guardados incluyendo los de campos inactivos con su etiqueta o clave (`ESC-004`), el historial de movimientos con usuario/fecha/motivo y enlaces a edición y movimientos; un artículo inactivo sigue accesible (no `404`, `ESC-008`) y un id inexistente devuelve `404`.
  - [ ] [CA-4] `POST /items/<id>` actualiza campos base editables y atributos (conservando inactivos, sin permitir cambiar `stock`, `status` por formulario ni `category_id`/`kind`), muestra errores `400`/`409` visibles sin perder lo introducido y redirige al detalle al éxito; `POST /items/<id>/deactivate` marca `active=false` lógicamente conservando el historial (`ESC-008`), sin rutas de borrado físico (`GET /delete/...` sigue `404`/`405`, `ESC-010`).
  - [ ] [CA-5] Las plantillas extienden `base.html`, escapan datos, son responsivas a 360px/1280px y `tests/test_web_items.py` cubre listado/filtros/paginación, alta con los 5 tipos, errores de validación, `ESC-003` (requerido `ram_gb` numérico en web), `ESC-004` (campo inactivo oculto en alta y visible en detalle) y `ESC-008` (baja lógica conserva detalle e historial).
- Pasos:
  - [ ] 1. Crear `hootsitp/web/items.py` con rutas de listado, alta, detalle, edición y baja lógica; helper para serializar opciones de campos y parsear formularios (`checkbox` ausente=false, número/decimal, fecha, select).
  - [ ] 2. Crear `templates/items/list.html`, `form.html` y `detail.html` extendiendo `base.html`, con render condicional por tipo de atributo y bloque de historial.
  - [ ] 3. Integrar `validate_item_attributes` y el manejo de errores (`ValueError`/`AttributeValidationError` → `400` visible) en alta/edición; asegurar que nunca se modifica stock/status por formulario.
  - [ ] 4. Crear `tests/test_web_items.py` cubriendo CA-1 a CA-5 y ejecutar `python3 -m pytest tests/test_web_items.py -q` y la suite completa; actualizar `docs/arquitectura.md`.
  - [ ] 5. Verificar manualmente en navegador a 360px y 1280px los flujos de alta, detalle, edición y baja; registrar evidencia.
- Verificación: `python3 -m pytest tests/test_web_items.py -q` → exit 0 (incluye `ESC-003`, `ESC-004`, `ESC-008` web); `python3 -m pytest -q` → exit 0.

### [S002-T9] Web de movimientos: mercancía y enseres con errores visibles
- Historia o requisito: RF-006, RF-007, RF-008, RNF-006, ESC-005, ESC-006, ESC-007, A001-3
- Cambio: Implementar `GET/POST /items/<id>/movements` con formulario e historial diferenciado por tipo de categoría: entradas/salidas de mercancía y eventos de estado/reasignación/baja de enseres; reutilizar los servicios transaccionales y mostrar errores de validación y `409` de stock insuficiente sin modificar el saldo.
- Archivos: crear `hootsitp/web/movements.py` · crear `templates/items/movements.html` · modificar `hootsitp/web/__init__.py` · crear `tests/test_web_movements.py` · modificar `docs/arquitectura.md`
- Interfaces: recibe `db`, `Item`, `Location`, `User`, `Movement`, `login_required`, `get_current_user`, `register_merchandise_movement`, `InsufficientStockError` y `register_enser_movement` (S002-T6); entrega rutas `GET/POST /items/<int:item_id>/movements`.
- Criterios de aceptación:
  - [ ] [CA-1] `GET /items/<id>/movements` sin sesión redirige a `/login`; ítem inexistente `404`; muestra historial cronológico con usuario, fecha, ubicación, motivo, tipo/cantidad o evento/estado, y un formulario adaptado al `kind`: mercancía (`type` in/out, `quantity`, `reason`, `location_id`) o enser (`event`, `status`, `location_id`, `responsible_id`, `reason`); las opciones de ubicaciones/responsables provienen de registros existentes y la maquetación es responsiva 360/1280.
  - [ ] [CA-2] `POST /items/<id>/movements` de mercancía registra `in` 10 y luego `out` 4 dejando stock 6 y ambos movimientos visibles en el historial (`ESC-005` web); una salida de 10 sobre stock 6 responde `409` con mensaje visible "Stock insuficiente", no crea movimiento y conserva stock 6 (`ESC-006` web); `quantity` inválida, motivo vacío o ubicación inexistente muestran error `400` visible sin crear movimiento.
  - [ ] [CA-3] `POST /items/<id>/movements` de enser con `event=estado`, `status=desgastado`, `location_id=Taller`, `reason="Falla de bisagra"` actualiza estado/ubicación y registra el evento visible en el historial (`ESC-007` web); `reasignacion` actualiza ubicación/responsable y `baja` deja `status=de_baja` y `active=false` conservando el historial; errores `400`/`404` se muestran en la página sin crear movimiento.
  - [ ] [CA-4] Ambos roles (`admin` y `operador`) autenticados pueden registrar movimientos; tras un POST exitoso se redirige a la misma pantalla de movimientos (o al detalle en `baja` si se indica) con el historial actualizado; no hay borrado físico ni mutaciones por GET.
  - [ ] [CA-5] `tests/test_web_movements.py` cubre CA-1 a CA-4, y las pruebas de API de movimientos siguen en verde; `docs/arquitectura.md` documenta las rutas y flujos web de movimientos.
- Pasos:
  - [ ] 1. Crear `hootsitp/web/movements.py` con GET/POST, parseo de formulario para ambos tipos, llamada a los servicios y mapeo de errores a `400`/`404`/`409` con mensajes visibles.
  - [ ] 2. Crear `templates/items/movements.html` extendiendo `base.html` con historial, formulario condicional por `category.kind` y bloque de error/success.
  - [ ] 3. Registrar el blueprint en `hootsitp/web/__init__.py` y enlazar desde el detalle de artículo (S002-T8).
  - [ ] 4. Crear `tests/test_web_movements.py` cubriendo `ESC-005`, `ESC-006`, `ESC-007`, validaciones, roles y 404; ejecutar `python3 -m pytest tests/test_web_movements.py tests/test_api_movements.py -q` y la suite completa; actualizar `docs/arquitectura.md`.
  - [ ] 5. Verificar manualmente a 360px y 1280px los flujos de movimiento y error; registrar evidencia.
- Verificación: `python3 -m pytest tests/test_web_movements.py tests/test_api_movements.py -q` → exit 0; `python3 -m pytest -q` → exit 0.

---

## S002-G4 — Administración web, verificación E2E y rendimiento

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S002-T10 | Web de administración: categorías y atributos dinámicos (solo admin) | 5 | S002-T4, S002-T7 | ⬜ |
| S002-T11 | Web de administración: ubicaciones y usuarios (solo admin) | 3 | S002-T7 | ⬜ |
| S002-T12 | Suite E2E de escenarios MVP, verificación responsiva y resultados | 2 | S002-T8, S002-T9, S002-T10, S002-T11 | ⬜ |
| S002-T13 | Prueba de carga RNF-001 (50.000 artículos, 50 usuarios) e índices de búsqueda | 5 | S002-T2, S002-T5, S002-T6 | ⬜ |

**Criterios de Aceptación del Grupo:**
- [ ] Un `admin` gestiona categorías, campos dinámicos, ubicaciones y usuarios desde la web; un `operador` recibe `403` y no puede mutar datos de administración.
- [ ] La suite E2E cubre `ESC-001` a `ESC-011` (con `ESC-009` sobre PostgreSQL real) y deja documentada la verificación responsiva 360px/1280px.
- [ ] La prueba de carga reproducible con 50.000 artículos y 50 usuarios concurrentes demuestra p95 < 500 ms en `GET /api/v1/items?page=1&page_size=25` sobre PostgreSQL.

### [S002-T10] Web de administración: categorías y atributos dinámicos (solo admin)
- Historia o requisito: RF-002, RF-003, RF-004, RF-005, RNF-006, ESC-002, ESC-003, ESC-004
- Cambio: Implementar `/admin/categories` solo para `admin`: listado de categorías con todos sus campos, alta/edición de categorías (nombre, tipo, activa), alta/edición/desactivación de campos dinámicos (clave, etiqueta, tipo, requerido, opciones, activo) con validaciones reutilizadas de T4 y errores visibles; añadir navegación de administración en `base.html`.
- Archivos: crear `hootsitp/web/admin_categories.py` · crear `templates/admin/categories.html` · modificar `hootsitp/web/__init__.py` · modificar `templates/base.html` · crear `tests/test_web_admin_categories.py` · modificar `docs/arquitectura.md`
- Interfaces: recibe `db`, `Category`, `CategoryField`, `roles_required`, `get_current_user` y helpers `validate_field_payload`/`serialize_field` (S002-T4); entrega rutas `GET /admin/categories`, `POST /admin/categories`, `POST /admin/categories/<int:category_id>`, `POST /admin/categories/<int:category_id>/fields` y `POST /admin/categories/<int:category_id>/fields/<int:field_id>`.
- Criterios de aceptación:
  - [ ] [CA-1] `GET /admin/categories` sin sesión redirige a `/login`; con `operador` devuelve `403` y ninguna ruta POST permite mutar; con `admin` lista todas las categorías (activas e inactivas) con sus campos activos/inactivos y formularios de alta/edición.
  - [ ] [CA-2] Alta/edición de categoría valida `name` no vacío <=120 y `kind` en `mercancia`/`enser`; duplicados (incluida concurrencia `IntegrityError`) muestran error `409` visible sin crear/duplicar; edición permite cambiar nombre y `active` (baja lógica, sin borrado físico); errores de validación muestran `400` visible.
  - [ ] [CA-3] Alta de campo reutiliza exactamente las reglas de API T4 (`key` regex, `label`, `type`, `required`, `options` de `select`; en formulario las opciones se envían como textarea una por línea y se normalizan a lista de strings no vacíos únicos), con errores `400`/`409` visibles y sin perder lo introducido; campos desconocidos/inválidos no se persisten.
  - [ ] [CA-4] Edición/desactivación de campo permite `label`, `required`, `options` y `active`; no permite cambiar `key`/`type`; desactivar (`active=false`) conserva el campo y los valores históricos de los artículos y el campo desaparece del formulario `/items/new` (`ESC-004`); campo inexistente o de otra categoría devuelve `404`.
  - [ ] [CA-5] Las pantallas extienden `base.html`, son responsivas a 360/1280 y `tests/test_web_admin_categories.py` cubre CA-1 a CA-4 (incluido `ESC-002` web y `ESC-003`/`ESC-004` mediante la UI).
- Pasos:
  - [ ] 1. Crear `hootsitp/web/admin_categories.py` con las rutas admin, parseo de formularios y reutilización de validadores de T4; mapear errores a códigos `400`/`404`/`409` con mensajes en español.
  - [ ] 2. Crear `templates/admin/categories.html` con secciones de categorías, formulario por categoría y listado/edición de campos; añadir enlaces de navegación en `base.html` visibles solo para `admin`.
  - [ ] 3. Registrar el blueprint en `hootsitp/web/__init__.py` y crear `tests/test_web_admin_categories.py` cubriendo roles, altas/ediciones/desactivaciones, duplicados, validaciones y `ESC-004`.
  - [ ] 4. Actualizar `docs/arquitectura.md`, ejecutar `python3 -m pytest tests/test_web_admin_categories.py -q` y la suite completa; verificar visualmente 360/1280 y registrar evidencia.
- Verificación: `python3 -m pytest tests/test_web_admin_categories.py -q` → exit 0; `python3 -m pytest -q` → exit 0.

### [S002-T11] Web de administración: ubicaciones y usuarios (solo admin)
- Historia o requisito: RF-002, RF-009, RNF-003, RNF-006, ESC-002
- Cambio: Implementar `/admin/locations` (alta, edición y baja lógica de ubicaciones con área y descripción) y `/admin/users` (alta con contraseña hasheada, edición de nombre/rol/activo y baja lógica) solo para `admin`, sin exponer jamás `password_hash`, con validaciones y errores visibles.
- Archivos: crear `hootsitp/web/admin_locations.py` · crear `hootsitp/web/admin_users.py` · crear `templates/admin/locations.html` · crear `templates/admin/users.html` · modificar `hootsitp/web/__init__.py` · crear `tests/test_web_admin_locations_users.py` · modificar `docs/arquitectura.md`
- Interfaces: recibe `db`, `Location`, `User`, `roles_required`, `get_current_user`, `hash_password`; entrega rutas `GET/POST /admin/locations`, `POST /admin/locations/<int:location_id>`, `GET/POST /admin/users` y `POST /admin/users/<int:user_id>`.
- Criterios de aceptación:
  - [ ] [CA-1] `GET /admin/locations` y `GET /admin/users` sin sesión redirigen a `/login`; con `operador` devuelven `403` y ningún POST permite mutar; con `admin` listan registros activos e inactivos.
  - [ ] [CA-2] Ubicaciones: alta valida `name` no vacío <=120 único (`409` visible si duplica, incluida concurrencia), `area` <=120 y `description` string; edición actualiza `name`, `area`, `description` y `active` (baja lógica sin borrado físico); errores `400`/`409` visibles sin perder lo introducido.
  - [ ] [CA-3] Usuarios: alta valida `name`, `email` no vacío único (`409`), `password` >=8 y `role` en `admin`/`operador`, guarda hash bcrypt, crea activo y redirige; edición permite `name`, `role` y `active` (baja lógica) sin campo de contraseña ni permitir cambiar `email`/`password_hash`; errores `400`/`409` visibles.
  - [ ] [CA-4] Ninguna respuesta HTML ni log incluye `password_hash`; los roles inválidos se rechazan; `users` y `locations` se degradan a baja lógica y los datos relacionados/historial no se borran.
  - [ ] [CA-5] Las pantallas extienden `base.html`, son responsivas 360/1280 y `tests/test_web_admin_locations_users.py` cubre CA-1 a CA-4 (incluida `ESC-002` web).
- Pasos:
  - [ ] 1. Crear `hootsitp/web/admin_locations.py` y `hootsitp/web/admin_users.py` con rutas GET/POST, validaciones equivalentes a la API y manejo de `IntegrityError`.
  - [ ] 2. Crear `templates/admin/locations.html` y `templates/admin/users.html` extendiendo `base.html`; añadir enlaces de administración en la navegación (visibles solo para `admin`).
  - [ ] 3. Registrar blueprints en `hootsitp/web/__init__.py` y crear `tests/test_web_admin_locations_users.py` cubriendo roles, validaciones, duplicados, hashes nunca expuestos y baja lógica.
  - [ ] 4. Actualizar `docs/arquitectura.md`, ejecutar `python3 -m pytest tests/test_web_admin_locations_users.py -q` y la suite completa; verificar visualmente 360/1280 y registrar evidencia.
- Verificación: `python3 -m pytest tests/test_web_admin_locations_users.py -q` → exit 0; `python3 -m pytest -q` → exit 0.

### [S002-T12] Suite E2E de escenarios MVP, verificación responsiva y resultados
- Historia o requisito: ESC-001 a ESC-011, RNF-006, A001-3, A001-5, A001-9
- Cambio: Crear una suite de integración E2E sobre la app real (test client) que recorra los escenarios `ESC-001` a `ESC-011` combinando web y API, añadir comprobaciones estáticas de maquetación responsiva 360/1280, documentar los resultados y la verificación manual en `docs/resultados-pruebas-sprint002.md`, y verificar que `sprint.py revisar` queda sin errores del Sprint 002.
- Archivos: crear `tests/test_mvp_e2e.py` · crear `tests/test_responsive.py` · crear `docs/resultados-pruebas-sprint002.md` · modificar `docs/arquitectura.md`
- Interfaces: Ninguna.
- Criterios de aceptación:
  - [ ] [CA-1] `tests/test_mvp_e2e.py` cubre de extremo a extremo: `ESC-001` (API 401/web 302), `ESC-002` (operador 403 API y web admin sin mutación), `ESC-003` (categoría `Laptops` + campo `ram_gb` number required rechaza/acepta en API y web), `ESC-004` (campo desactivado oculto en alta y valor histórico visible en detalle/API), `ESC-005` y `ESC-006` (in/out y 409 visible sin movimiento), `ESC-007` (enser estado+reasignación con historial), `ESC-008` (baja lógica oculta por defecto y visible por detalle/historial), `ESC-010` (GET delete 404/405 sin mutar) y `ESC-011` (configuración compose/entrypoint/migraciones sin MySQL ni secretos versionados).
  - [ ] [CA-2] `ESC-009` queda cubierto por la suite existente ejecutada dentro de `bash scripts/test-postgres.sh` (sin skip); el resultado se registra con el comando y el conteo de ejecutados/omitidos.
  - [ ] [CA-3] `tests/test_responsive.py` verifica que las plantillas clave (`login`, `base`, `dashboard`, `items/form`, `items/detail`, `items/movements`, `admin/*`) incluyen `viewport`, extienden `base.html` y que `static/css/app.css` contiene `box-sizing: border-box`, `max-width`, `width: 100%` y media query móvil sin anchos fijos mayores a 360px; la verificación manual a 360px y 1280px de login, `/`, alta de artículo, movimientos y administración se documenta sin desbordamiento horizontal.
  - [ ] [CA-4] `docs/resultados-pruebas-sprint002.md` registra: comandos ejecutados (`python3 -m pytest -q`, `bash scripts/test-postgres.sh`), resultados con conteos, cobertura de escenarios `ESC-001` a `ESC-011`, verificación responsiva manual y limitaciones conocidas; `python3 .agent/sprint-planner/scripts/sprint.py revisar .` devuelve OK para el Sprint 002.
  - [ ] [CA-5] `docs/arquitectura.md` queda sincronizado con todos los componentes del sprint (migraciones, atributos, enseres, web, admin, pruebas y rendimiento) sin marcadores obsoletos de "pendiente" para lo implementado.
- Pasos:
  - [ ] 1. Crear `tests/test_mvp_e2e.py` con un fixture de usuarios admin/operador, categorías, ubicaciones y flujos encadenados web+API para `ESC-001` a `ESC-008`, `ESC-010` y `ESC-011`; reutilizar fixtures cuando sea posible y no duplicar datos entre tests.
  - [ ] 2. Crear `tests/test_responsive.py` con las comprobaciones estáticas de plantillas/CSS y el listado de pantallas verificadas manualmente.
  - [ ] 3. Ejecutar `bash scripts/test-postgres.sh` (incluye `ESC-009`), `python3 -m pytest -q` y `python3 .agent/sprint-planner/scripts/sprint.py revisar .`; registrar evidencia y resultados en `docs/resultados-pruebas-sprint002.md`.
  - [ ] 4. Revisar y actualizar `docs/arquitectura.md` final; comprobar manualmente las pantallas a 360px y 1280px y anotar el resultado en el documento de resultados.
- Verificación: `python3 -m pytest tests/test_mvp_e2e.py tests/test_responsive.py -q` → exit 0; `bash scripts/test-postgres.sh` → exit 0 con `ESC-009` ejecutado; `python3 .agent/sprint-planner/scripts/sprint.py revisar .` → OK para el Sprint 002.

### [S002-T13] Prueba de carga RNF-001 (50.000 artículos, 50 usuarios) e índices de búsqueda
- Historia o requisito: RNF-001, RF-010, A001-1
- Cambio: Crear un script reproducible que siembra 50.000 artículos y 50 usuarios en PostgreSQL, ejecuta peticiones concurrentes autenticadas a `GET /api/v1/items?page=1&page_size=25` midiendo latencias y verificando p95 < 500 ms; añadir una migración de índices PostgreSQL si la medición lo requiere (por ejemplo GIN trigram para búsqueda de texto) y documentar resultados.
- Archivos: crear `scripts/load_test_items.py` · crear `migrations/versions/0002_item_search_indexes.py` (o siguiente revisión) · crear `tests/test_load_test_script.py` · crear `docs/resultados-carga-sprint002.md` · modificar `docs/arquitectura.md`
- Interfaces: recibe `create_app`, modelos y `DATABASE_URL` para sembrar; script CLI `python3 scripts/load_test_items.py --base-url URL --items 50000 --users 50 --requests 1000 --max-p95-ms 500` que imprime `n`, `p50_ms`, `p95_ms`, `max_ms` y devuelve exit 0 solo si p95 < umbral, exit 1 si lo supera y exit 2 ante error de configuración.
- Criterios de aceptación:
  - [ ] [CA-1] El script siembra 50.000 artículos activos (categorías y ubicaciones de prueba, con datos de búsqueda variados) y 50 usuarios activos en la base indicada por `DATABASE_URL`, de forma repetible y aislada con un prefijo/marcador de prueba; no requiere introducir credenciales de producción y no deja la app en estado inconsistente si falla.
  - [ ] [CA-2] Autentica a los 50 usuarios contra la API (login real) y lanza al menos 1.000 peticiones `GET /api/v1/items?page=1&page_size=25` desde 50 hilos concurrentes; calcula percentiles con la fórmula documentada y falla con exit 1 si `p95_ms >= 500`.
  - [ ] [CA-3] Existe una migración posterior a la inicial con índices orientados a las consultas de `GET /api/v1/items` (al menos un índice compuesto útil para filtros activos y búsqueda; si el dialecto es PostgreSQL añade índices GIN trigram con `pg_trgm` para `name`/`serial_number`/`manufacturer`), con `upgrade` y `downgrade` válidos y compatibles con SQLite en tests.
  - [ ] [CA-4] La ejecución real contra PostgreSQL con 50.000 artículos y 50 usuarios concurrentes termina con exit 0 y p95 < 500 ms; el resultado (fecha, comando, n, p50, p95, max, entorno) queda en `docs/resultados-carga-sprint002.md`; si la primera medición falla, se optimiza dentro del ticket sin cambiar el contrato de la API y se repite.
  - [ ] [CA-5] `tests/test_load_test_script.py` cubre el cálculo de percentiles, validación de argumentos/umbral y salida ante error sin necesitar la base de datos; `python3 -m pytest -q` y `bash scripts/test-postgres.sh` siguen en verde.
- Pasos:
  - [ ] 1. Crear `scripts/load_test_items.py` con funciones separadas para sembrar (SQLAlchemy bulk), autenticar (HTTP real), medir concurrencia (`ThreadPoolExecutor` + `urllib.request`/`http.client` con cookies), calcular percentiles y reportar; pruebas unitarias en `tests/test_load_test_script.py`.
  - [ ] 2. Levantar la app con Docker/PostgreSQL, sembrar y ejecutar la medición base con `--items 50000 --users 50 --requests 1000 --max-p95-ms 500`; registrar la primera medición.
  - [ ] 3. Según el resultado, añadir `migrations/versions/0002_item_search_indexes.py` (índices B-tree/GIN con `pg_trgm` condicionales por dialecto) y aplicar `flask --app wsgi db upgrade`; repetir la medición hasta obtener p95 < 500 ms.
  - [ ] 4. Escribir `docs/resultados-carga-sprint002.md`, actualizar `docs/arquitectura.md` (índices y rendimiento) y ejecutar `python3 -m pytest tests/test_load_test_script.py -q`, `python3 -m pytest -q` y `bash scripts/test-postgres.sh`.
- Verificación: `python3 -m pytest tests/test_load_test_script.py -q` → exit 0; `python3 scripts/load_test_items.py --base-url http://127.0.0.1:5000 --items 50000 --users 50 --requests 1000 --max-p95-ms 500` → exit 0 con `p95_ms < 500` registrado en `docs/resultados-carga-sprint002.md`; `python3 -m pytest -q` → exit 0.

---

## Plan de Ejecución Sugerido

| Fase | Tickets | Objetivo |
|---|---|---|
| Fase 1 (días 1-2) | S002-T1, S002-T2, S002-T3 | Base reproducible: comando único de pruebas, PostgreSQL real, migraciones y bootstrap Docker; sincronizar docs/empaquetado. |
| Fase 2 (días 3-5) | S002-T4, S002-T5, S002-T6 | API y reglas de atributos dinámicos y ciclo de vida de enseres con pruebas TDD. |
| Fase 3 (días 6-10) | S002-T7, S002-T8, S002-T9 | Web operativa completa: dashboard, artículos y movimientos con atributos dinámicos y errores visibles. |
| Fase 4 (días 11-15) | S002-T10, S002-T11, S002-T12, S002-T13 | Administración web, suite E2E/responsive y prueba de carga RNF-001; cierre documentado. |

---

## Riesgos y Mitigación

| # | Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|---|
| 1 | La prueba de carga RNF-001 no alcanza p95 < 500 ms con búsqueda `q` en 50k filas. | Media | Medio | T13 incluye migración de índices GIN trigram/compuestos y repetición de medición dentro del ticket; la API mantiene contrato. |
| 2 | Cambiar el login web o `templates/login.html` rompe tests existentes de Sprint 001 (`max-width`, `width: 100%`, redirección 302). | Media | Medio | T7 exige preservar esos atributos y ejecutar `tests/test_auth.py` y `tests/test_sprint001_tester.py` antes de cerrar el grupo. |
| 3 | La validación estricta de atributos rompe los tests de Sprint 001 que usan `attributes={"color": ...}` sin `CategoryField`. | Alta | Medio | T5 define explícitamente que solo se validan campos definidos activos y se aceptan claves legacy/desconocidas; prueba de regresión incluida. |
| 4 | El contenedor PostgreSQL de `scripts/test-postgres.sh` choca con puertos ocupados o deja contenedores huérfanos. | Media | Medio | T1 usa puerto libre aleatorio/local y `trap` de limpieza; prueba de script y verificación real. |
| 5 | Los eventos de enser y la baja lógica no conservan historial o dejan estados ambiguos (`de_baja` vs `active`). | Media | Alto | T6 fija contrato explícito: `baja` deja `status="de_baja"` y `active=False`, conserva ítem accesible e historial; pruebas de rollback y `ESC-007`/`ESC-008`. |
| 6 | El alcance de 56 SP es alto para 2 semanas (velocidad histórica: Sprint 001 completó 29 SP + 2 SP de bug). | Media | Alto | Grupos pequeños con cierre y commit por grupo; si el alcance se desvía, se registra decisión y se replanifica antes de tocar el backlog. |

---

## Resumen del Sprint

| Métrica | Valor |
|---|---|
| Total de Tickets | 13 |
| Total Story Points | 56 SP |
| Tickets Alta Prioridad | 10 |
| Tickets Media Prioridad | 3 |
| Tickets Baja Prioridad | 0 |
| Tickets con TDD: sí | 4 (S002-T4, S002-T5, S002-T6, S002-T7) |
| Grupos | 4 (S002-G1 a S002-G4) |

---

## Definition of Done del sprint
- [ ] DOD-1: La suite completa pasa en SQLite y sobre PostgreSQL real, incluido `ESC-009` sin omisiones → `python3 -m pytest -q` y `bash scripts/test-postgres.sh` → exit 0 y 0 skipped.
- [ ] DOD-2: El arranque reproducible sobre volumen vacío aplica migraciones, crea el admin de bootstrap, permite login API/web y responde `/health` 200 sin duplicar datos al reiniciar → `docker compose down -v && docker compose up --build -d` + `curl -s http://127.0.0.1:5000/health` + login API/web + segundo arranque → `/health` 200, login 200 y un único usuario admin.
- [ ] DOD-3: Todos los escenarios `ESC-001` a `ESC-011` del MVP pasan de extremo a extremo en web y API → `python3 -m pytest tests/test_mvp_e2e.py tests/test_web_items.py tests/test_web_movements.py tests/test_web_admin_categories.py tests/test_web_admin_locations_users.py -q` → exit 0.
- [ ] DOD-4: Atributos dinámicos y enseres cumplen `ESC-003`, `ESC-004` y `ESC-007`: validación de los 5 tipos/requeridos, campos inactivos ocultos en alta y valores históricos visibles, e historial completo de eventos → `python3 -m pytest tests/test_item_attributes.py tests/test_enser_lifecycle.py -q` → exit 0 y verificación manual del detalle.
- [ ] DOD-5: La interfaz web es responsiva sin desbordamiento horizontal a 360px y 1280px en login, dashboard, alta de artículo, movimientos y administración → `python3 -m pytest tests/test_responsive.py -q` + revisión manual en navegador → exit 0 y resultado anotado en `docs/resultados-pruebas-sprint002.md`.
- [ ] DOD-6: Se cumple RNF-001 con 50.000 artículos y 50 usuarios concurrentes: p95 < 500 ms en `GET /api/v1/items?page=1&page_size=25` sobre PostgreSQL → `python3 scripts/load_test_items.py --base-url http://127.0.0.1:5000 --items 50000 --users 50 --requests 1000 --max-p95-ms 500` → exit 0 con p95 < 500 ms registrado en `docs/resultados-carga-sprint002.md`.
- [ ] DOD-7: Seguridad y documentación al día: sin secretos versionados ni credenciales hardcodeadas, `docs/arquitectura.md`, `README.md` y `docs/sprints.md` sincronizados con el código y `docs/seguridad.md` sin hallazgos SEC Críticos/Altos abiertos → `python3 .agent/seguridad/scripts/seguridad.py controles .` y `git ls-files | grep -E '(^|/)\\.env$'` → controles OK, sin `.env` versionado y docs sin contradicciones obsoletas.
- [ ] DOD-8: El cierre del sprint queda registrado con verificación final y documentación completa (`Cierre` en `docs/documentacion-backlog-sprint002.md`, SP en `docs/sprints.md`, postmortem del sprint) → `python3 .agent/sprint-planner/scripts/sprint.py revisar .` → OK y lectura de las secciones 8 y 9 de la documentación.
