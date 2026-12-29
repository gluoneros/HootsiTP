# Documentación del backlog — Sprint 001: Fundación, PostgreSQL, Auth y Mercancía

Backlog: `backlog-sprint001.md` · Referencias: `spec.md`, `arquitectura.md`, `brechas.md`

## 1. Contexto y objetivo
HootsiTP parte de un prototipo CRUD mínimo en Flask + SQLAlchemy + MySQL (`app.py`, ~99 líneas) con 0 pruebas, duplicación de `db`/`Inventory` (`utils/db.py`, `models/inventorys.py`), borrado físico por `GET /delete/<id>` y configuración Docker incoherente. No existe `docs/historias_usuario.md`: se trabaja directamente con los requisitos y escenarios aprobados en `docs/spec.md` (supuesto explícito).

**Objetivo del Sprint 001:** entregar la fundación Flask (`create_app`) + PostgreSQL, retirar la duplicación legacy y el borrado por `GET`, implementar autenticación/RBAC y catálogos base (`users`, `locations`, `categories`), y completar el primer flujo vertical de artículos y movimientos de mercancía (`in`/`out`) con pruebas automáticas (`pytest -q`).

**Fuera de alcance en este sprint:** atributos dinámicos (`RF-004`/`RF-005`), ciclo de vida de enseres (`RF-008`), dashboard y vistas web CRUD completas (`RF-011`, `RNF-006`), prueba de carga 50k filas (`RNF-001`), etiquetas QR/CSV (`RF-014` Won't) y revisión/purga del `.env` histórico en git.

## 2. Hallazgos
| ID | Hallazgo | Evidencia | Efecto en el plan |
|---|---|---|---|
| H-01 | No existe backlog previo ni `docs/historias_usuario.md`; `sprint.py retomar .` respondió `No hay backlog activo`. | Salida de `python3 .agent/sprint-planner/scripts/sprint.py retomar .` (exit 1) | Se planifica Sprint 001 directamente desde `docs/spec.md` y `docs/brechas.md` (supuesto documentado). |
| H-02 | `python` no existe en `PATH`; se debe usar `python3` (`/usr/bin/python3`, Python 3.14.4). `.venv` solo contiene `pip 25.1.1`. | `/usr/bin/python3 --version` → `3.14.4`; `.venv/bin/pip list` → solo `pip` | `pytest -q` se ejecuta con `/home/usuario/.local/bin/pytest` sobre `/usr/bin/python3`. |
| H-03 | En `/usr/bin/python3` ya están instalados `Flask 3.1.3`, `Flask-SQLAlchemy 3.1.1`, `SQLAlchemy 2.0.52`, `psycopg2-binary 2.9.12`, `bcrypt 5.0.0`, `gunicorn 26.1.0`, `python-dotenv 1.2.3` y `pytest 9.1.1` (no `argon2-cffi` ni `psycopg` v3). | `/usr/bin/python3 -m pip list` | Se eligen `bcrypt` (`RNF-003`) y `psycopg2-binary` (`RF-013`) para evitar bloqueos de instalación al ejecutar `pytest -q`. |
| H-04 | Duplicación de `db` e `Inventory` entre `app.py` y `utils/db.py` + `models/inventorys.py`; `index.py` llama `db.create_all()` sobre `utils.db.db` sin inicializar. | `app.py:9-21`, `utils/db.py:1-3`, `models/inventorys.py:4-14`, `index.py:1-8` | Cubierto por `S001-T1` y `S001-T3`. |
| H-05 | Borrado físico por `GET /delete/<int:item_id>` y mezcla HTML/JSON en `/additem`. | `app.py:24-53`, `app.py:70-75` | Eliminado en `S001-T3` (`RF-009`, `RF-012`). |
| H-06 | `config.py`, `requirements.txt` y `docker-compose.yml` usan MySQL, `contactsdb`, `MYSQL_ROOT_PASSWORD: root` y sin volumen persistente; `Dockerfile` deja etapa `alpine:3.20.2` sin usar y ejecuta `python:3.8`. | `config.py:7-12`, `requirements.txt:9`, `docker-compose.yml:15-18`, `Dockerfile:1-15` | Reescritos en `S001-T2` (`RF-013`, `RNF-004`, `RNF-007`). |
| H-07 | `.agent/desarrollador-sprint/scripts/tickets.py` solo define `codex`, `opencode` y `pi` en `AGENTES`; falta `agy` aunque sí está instalado en `/home/usuario/.local/bin/agy`. | `.agent/desarrollador-sprint/scripts/tickets.py:11-13` | Antes de lanzar con `agy`, configurar `.git/tickets/agentes.json` o omitir `agy`. |
| H-08 | `git status` muestra cambios locales sin commitear por el movimiento de `.agent/planeacion-v2/*` a `.agent/{desarrollador-sprint,sprint-planner}/`. | `git status --short` | Limpiar/commitear esos cambios antes de usar `tickets.py lanzar` o `cerrar-grupo`. |
| H-09 | `innovacionEduca/argon-dashboard-django-master/.env` existe en el historial git (`64444bb` añadido, `53cb778` borrado). | `git log --all --stat -- '*.env' '.env'` | Queda en "Sin planificar" pendiente de confirmación del usuario (`docs/spec.md` §10). |

## 3. Decisiones
### DEC-01: Autenticación por cookie de sesión Flask compartida entre web y API (2026-12-29)
- Contexto: `docs/spec.md` §10 deja abierta la elección entre cookie de sesión compartida vs. JWT/token para `/api/v1`.
- Opciones: A (cookie de sesión HTTP-only compartida, simple con web+API en mismo origen, fácil de revocar en logout) · B (JWT bearer token, útil para clientes móviles/externos pero añade manejo de expiración/refresh/blacklist).
- Elegida y por qué: A como decisión reversible para destrabar `S001-T4` y el MVP; si el usuario prefiere JWT en el futuro, se cambia solo en `hootsitp/auth/`.
- Quién decidió: agente (reversible — **pendiente de confirmación del usuario antes de lanzar `S001-G2`**).
- Revisar si: el usuario elige JWT/token al responder `docs/spec.md` §10.

### DEC-02: Hashing con `bcrypt` y driver `psycopg2-binary` (2026-12-29)
- Contexto: `RNF-003` admite `bcrypt` o `Argon2`; `RF-013` exige PostgreSQL sin fijar driver.
- Opciones: A (`bcrypt` + `psycopg2-binary`, ya instalados en `/usr/bin/python3`) · B (`argon2-cffi` + `psycopg[binary]`, requieren instalación adicional en el entorno).
- Elegida y por qué: A para garantizar cumplimiento inmediato de la spec y ejecución reproducible de `pytest -q` en este entorno.
- Quién decidió: agente (reversible — alineada con `docs/spec.md`).
- Revisar si: se fija un `pyproject.toml` / entorno Docker con dependencias distintas.

### DEC-03: Registro automático de blueprints de `/api/v1` por convención (2026-12-29)
- Contexto: `desarrollador-sprint/scripts/tickets.py` solo ejecuta en paralelo tickets cuyos archivos en `- Archivos:` sean disjuntos. Si `T5`, `T6` y `T7` editaran `hootsitp/__init__.py` no podrían correr en paralelo.
- Opciones: A (registro automático en `hootsitp/api/__init__.py` con `importlib.util.find_spec` sobre la lista fija `users`, `locations`, `categories`, `items`, `movements`) · B (edición manual en cada ticket, serializando `T5` → `T6` → `T7`).
- Elegida y por qué: A permite ejecutar hasta 3 agentes en paralelo en `S001-G2` sin conflictos de merge y con una lista explícita (sin escanear módulos arbitrarios).
- Quién decidió: agente (reversible).
- Revisar si: se agrega un módulo nuevo fuera de esa lista fija.

### DEC-04: Tests por defecto en SQLite en memoria + PostgreSQL opcional por `TEST_DATABASE_URL` (2026-12-29)
- Contexto: No hay instancia PostgreSQL confirmada corriendo en local para cada worktree de `pytest -q`.
- Opciones: A (`JSON().with_variant(JSONB(), "postgresql")` y SQLite en memoria por defecto, con tests de concurrencia `ESC-009` activados cuando exista `TEST_DATABASE_URL`) · B (exigir PostgreSQL activo para cualquier ejecución de `pytest`).
- Elegida y por qué: A permite verificación rápida en cada worktree y conserva compatibilidad real `JSONB` + `FOR UPDATE` en PostgreSQL.
- Quién decidió: agente (reversible).
- Revisar si: se levanta PostgreSQL de pruebas en CI o local para ejecutar siempre `ESC-009`.

## 4. Riesgos y puntos de atención
| Riesgo o caso | Impacto | Ticket que lo cubre |
|---|---|---|
| `quantity` enviado como booleano (`true` en Python es subclase de `int`), decimal o `<= 0` en salidas de mercancía | Medio: corrompería saldo o lanzaría `500` | `S001-T9` (CA-1) |
| Race condition en dos salidas simultáneas (`ESC-009`): SQLite no aplica bloqueo `SELECT ... FOR UPDATE` igual que PostgreSQL | Alto: `RNF-002` solo queda 100% verificado con PostgreSQL real | `S001-T9` (CA-4, test condicional con `TEST_DATABASE_URL`) |
| `password_hash` filtrado en respuestas de `login`, `GET /users`, `POST /users` o `PATCH /users` | Alto: incumplimiento de `RNF-003` | `S001-T4` (CA-1), `S001-T5` (CA-2, CA-3) |
| Usuario inactivo (`active=False`) intentando iniciar sesión o acceder con sesión existente | Medio: bypass de baja lógica | `S001-T4` (CA-1, `get_current_user` debe verificar `user.active`) |
| Artículo `enser` recibiendo movimiento `in`/`out` de mercancía o `PATCH /items` alterando `stock` directamente | Alto: rompe invariantes de `OBJ-1` y `OBJ-2` | `S001-T8` (CA-3), `S001-T9` (CA-5) |
| Falta de `SECRET_KEY` o `DATABASE_URL` en despliegue real | Alto: fallo de arranque o sesión insegura (`RNF-004`) | `S001-T1` (CA-5), `S001-T2` (CA-4) |
| `agy` incluido en `--agentes` sin estar en `.git/tickets/agentes.json` | Bajo: `tickets.py lanzar` aborta con `agente desconocido: agy` | Hallazgo `H-07` (antes de lanzar) |

## 5. Bitácora
- 2026-12-29 · Generación inicial de Sprint 001 (`sprints.md`, `backlog-sprint001.md`, `documentacion-backlog-sprint001.md`) desde `spec.md`, `arquitectura.md`, `brechas.md` y lectura de código/entorno · Pendiente de aprobación del usuario y limpieza de `git status` · Siguiente: confirmar `DEC-01` y lanzar `S001-G1` (`S001-T1` primero).

- 2026-12-29 · S001-T1 integrado por codex

- 2026-12-29 · S001-T2 integrado por codex

- 2026-12-29 · S001-T3 integrado por opencode

- 2026-12-29 · grupo S001-G1 aprobado y cerrado

- 2026-12-29 · S001-T4 integrado por codex

- 2026-12-29 · S001-T5 integrado por codex

- 2026-12-29 · S001-T6 integrado por opencode

- 2026-12-29 · S001-T7 integrado por codex

- 2026-12-29 · grupo S001-G2 aprobado y cerrado

- 2026-12-29 · S001-T8 integrado por codex

- 2026-12-29 · S001-T9 integrado por codex

- 2026-12-29 · grupo S001-G3 aprobado y cerrado

- 2026-12-29 · pruebas de sprint por opencode:github-copilot/claude-sonnet-4.6: NO VÁLIDO

- 2026-12-29 · pruebas de sprint por opencode:deepseek/deepseek-v4-pro: CON DEFECTOS

- 2026-12-29 · S001-BUG1 integrado por codex

- 2026-12-29 · grupo S001-G90 aprobado y cerrado

## 6. Errores y bloqueos
| Ticket | Qué falló | Qué se intentó | Estado |
|---|---|---|---|
| — | Sin ejecuciones de desarrollo aún. | — | — |

- S001-T1 (codex, intento 1): pruebas en rojo: ckages/playwright/_impl/_connection.py", line 43, in <module>
    from playwright._impl._greenlets import EventGreenlet
  File "/home/usuario/.local/lib/python3.14/site-packages/playwright/_impl/_greenlets.py", line 17, in <module>
    import greenlet
ModuleNotFoundError: No module named 'greenlet'

- S001-T7 (pi, intento 1): reporte sin evidencia de: CA-1, CA-2, CA-3

- S001-T8 (codex, intento 1): reporte sin evidencia de: ...

## 7. Registro de desarrollo por ticket
Se completará automáticamente al integrar cada ticket con `.agent/desarrollador-sprint/scripts/tickets.py`.

### [S001-T1] App factory Flask, config por entorno y modelos base PostgreSQL
- Agente: codex · 2026-12-29
- Implementación: hootsitp/__init__.py, hootsitp/config.py, hootsitp/errors.py, hootsitp/extensions.py, hootsitp/models/__init__.py, hootsitp/models/catalog.py, hootsitp/models/item.py, hootsitp/models/movement.py, hootsitp/models/user.py, tests/conftest.py, tests/test_app_factory.py
- Evidencia: `python3 -m pytest -p no:playwright -q` → exit 0 en la rama del ticket y en la del grupo
- Reporte del agente:
  # Reporte S001-T1
  
  - [CA-1] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_app_factory.py::test_factory_config_and_health tests/test_app_factory.py::test_config_reads_environment_and_override` → 2 passed; `create_app` toma `DATABASE_URL`/`SECRET_KEY` del entorno, respeta override, enlaza la instancia compartida `db` y `/health` devuelve `200 {"status":"ok"}`.
  - [CA-2] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_app_factory.py::test_item_model_has_base_and_dynamic_fields` → 1 passed; confirma campos base, ausencia de `mac_address`, variante PostgreSQL JSONB, stock, status nullable y active.
  - [CA-3] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_app_factory.py -k 'api_http_errors or error_response'` → 6 passed; las rutas API 400/401/403/404/409 dan el objeto JSON exacto y un 404 HTML conserva `text/html`.
  - [CA-4] `rg -ni 'mysql|secret_key\\s*=\\s*["\\x27][^"\\x27]+|password\\s*=\\s*["\\x27][^"\\x27]+' hootsitp` → sin coincidencias.
  - [CA-5] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_app_factory.py::test_missing_database_url_fails_outside_testing` → 1 passed; sin URL ni testing lanza `RuntimeError` que indica que falta `DATABASE_URL`.
  - Verificación global: `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q` → 11 passed.
  - Integridad: `git diff --check` → sin errores.
  
  ## Hallazgos, decisiones y pendientes
  
  - El `pytest -q` directo intentó cargar un plugin global de Playwright y falló porque este entorno carece de `greenlet`. Con carga automática desactivada y `PYTHONPATH=.` corrieron las pruebas del ticket y pasaron; no se agregaron dependencias.
  - La instrucción local de arquitectura pide actualizar `docs/arquitectura.md` cuando se cambian componentes o interfaces, pero la instrucción explícita del ticket prohíbe modificar `docs/`. Se respetó la prohibición; la arquitectura queda pendiente de actualización.
  - Se mantuvo la configuración sin URL para ejecución normal como error claro; testing usa `TEST_DATABASE_URL` si está presente o `sqlite:///:memory:`.
- Revisión: pendiente del usuario

### [S001-T2] Docker Compose PostgreSQL, requirements.txt y entrada WSGI
- Agente: codex · 2026-12-29
- Implementación: .env.example, Dockerfile, docker-compose.yml, requirements.txt, tests/test_config_files.py, wsgi.py
- Evidencia: `python3 -m pytest -p no:playwright -q` → exit 0 en la rama del ticket y en la del grupo
- Reporte del agente:
  # Reporte S001-T2
  
  ## Criterios de aceptación
  
  - [CA-1] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_config_files.py` → 7 passed; verificaciones estáticas de Compose incluidas.
  - [CA-2] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_config_files.py` → 7 passed; verificación estática de Dockerfile incluida.
  - [CA-3] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_config_files.py` → 7 passed; verificación estática de requirements incluida.
  - [CA-4] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_config_files.py` → 7 passed; verificaciones estáticas de `.env.example` y `wsgi.py` incluidas.
  
  ## Hallazgos, decisiones y pendientes
  
  - `pytest -q` → no llegó a cargar pruebas: el plugin global `pytest_playwright` falló al importar `greenlet` (`ModuleNotFoundError`).
  - `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q` → 18 passed, exit 0. Se desactivó la carga automática del plugin externo para aislar la suite del entorno global.
  - Se eligió `python:3.12-slim` según la opción del ticket; el contenedor instala `requirements.txt` y arranca `wsgi:app` con Gunicorn en `0.0.0.0:5000`.
  - Se añadió Compose con PostgreSQL 16, healthcheck `pg_isready`, volumen nombrado `pgdata` y configuración interpolada desde `.env`.
  - `docs/arquitectura.md` no se modificó porque las reglas de este ticket prohíben cambios en `docs/`; su descripción de componentes actuales puede quedar desactualizada.
  - No se ejecutó Docker Compose ni una prueba de conexión PostgreSQL; el ticket pide pruebas de configuración estáticas sin daemon.
- Revisión: pendiente del usuario

### [S001-T3] Retirar duplicación legacy y borrado físico por GET
- Agente: opencode · 2026-12-29
- Implementación: app.py, index.py, models/inventorys.py, routes/routes.py, tests/test_no_get_delete.py, utils/db.py
- Evidencia: `python3 -m pytest -p no:playwright -q` → exit 0 en la rama del ticket y en la del grupo
- Reporte del agente:
  # Reporte S001-T3
  
  - [CA-1] `PYTHONPATH=. pytest -p no:playwright -q tests/test_no_get_delete.py::test_get_delete_routes_404_and_do_not_modify_database` → 2 passed (parametrizado para `app.py` e `index.py`): `GET /delete/<id>` y `GET /api/v1/items/<id>/delete` responden `404` y el artículo existente permanece en BD sin cambios.
  - [CA-2] `PYTHONPATH=. pytest -p no:playwright -q tests/test_no_get_delete.py::test_legacy_db_module_reexports_single_instance tests/test_no_get_delete.py::test_legacy_inventory_model_is_not_duplicated` → 2 passed: `utils.db.db is hootsitp.extensions.db is hootsitp.db`; `models/inventorys.py` re-exporta `Item` canónico y no expone ni define `Inventory`.
  - [CA-3] `PYTHONPATH=. pytest -p no:playwright -q tests/test_no_get_delete.py::test_entrypoints_are_thin_factory_wrappers` → 2 passed: `app.py` e `index.py` importan `create_app` de `hootsitp`, no contienen `create_all` ni `SQLAlchemy(`, su único `app.run` está en `__main__` con `host="0.0.0.0"` y `debug=False`, y la app resultante comparte `hootsitp.extensions.db` y responde `200` en `/health`.
  - [CA-4] `PYTHONPATH=. pytest -p no:playwright -q tests/test_no_get_delete.py::test_routes_module_has_no_commented_physical_delete_routes` → 1 passed: `routes/routes.py` no contiene rutas ni comentarios/bloques de borrado físico.
  - [Verificación] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q` → `18 passed in 0.08s` (exit 0); `PYTHONPATH=. pytest -p no:playwright -q` → `18 passed in 0.08s` (exit 0).
  
  ## Hallazgos
  - El comando literal `pytest -q` falla en este entorno antes de recolectar pruebas porque el plugin global `pytest-playwright` importa `greenlet`, que no está instalado; además el script `pytest` no añade el directorio del repo a `sys.path`. Se ejecutó la suite completa con `PYTHONPATH=. pytest -p no:playwright -q` y con `python3 -m pytest` deshabilitando plugins automáticos: 18 pruebas en verde en ambos casos. No se modificó el entorno ni se añadieron dependencias.
  
  ## Decisiones tomadas
  - `app.py` e `index.py` llaman ambos directamente a `create_app()` para mantener el punto de entrada `app` en ambos módulos.
  - `utils/db.py` y `models/inventorys.py` quedan como re-exportaciones mínimas de compatibilidad, sin lógica ni modelos duplicados.
  - `routes/routes.py` conserva solo el blueprint y la ruta `/add`, eliminando los bloques comentados de `/`, `/edit` y `/delete/<id>` y los imports no usados.
  
  ## Pendientes
  - `docs/arquitectura.md` no se actualizó porque las reglas del ticket prohíben modificar `docs/`; su sección de componentes aún describe el estado previo a este ticket y conviene actualizarla en un cambio autorizado.
  - `config.py` legacy (lectura obligatoria de variables `MYSQL_*`) queda en el repo fuera del alcance de S001-T3.
- Revisión: pendiente del usuario

### [S001-T4] Autenticación con bcrypt, sesiones y RBAC (admin/operador)
- Agente: codex · 2026-12-29
- Implementación: hootsitp/__init__.py, hootsitp/api/__init__.py, hootsitp/api/auth.py, hootsitp/auth/__init__.py, hootsitp/auth/decorators.py, hootsitp/auth/security.py, hootsitp/web/__init__.py, hootsitp/web/auth.py, templates/login.html, tests/test_auth.py
- Evidencia: `python3 -m pytest -p no:playwright -q` → exit 0 en la rama del ticket y en la del grupo
- Reporte del agente:
  # Reporte S001-T4
  
  [CA-1] `PYTHONPATH=. pytest -q -p no:playwright` → prueba `test_api_login_valid_invalid_inactive_and_no_hash` aprobada; credenciales inválidas/inactivas dan `401` uniforme, login válido no expone `password_hash`.
  [CA-2] `PYTHONPATH=. pytest -q -p no:playwright` → prueba `test_api_logout_requires_session_and_clears_it` aprobada; `401` sin sesión y `200` al cerrar sesión.
  [CA-3] `PYTHONPATH=. pytest -q -p no:playwright` → prueba `test_decorators_return_api_401_403_and_web_redirect` aprobada; redirección web `302`, API `401` y rol insuficiente `403`.
  [CA-4] `PYTHONPATH=. pytest -q -p no:playwright` → prueba `test_api_blueprint_auto_registers_existing_modules` aprobada; blueprint opcional detectado por `find_spec` registrado bajo `/api/v1`.
  [CA-5] `PYTHONPATH=. pytest -q -p no:playwright` → pruebas de formulario y layout aprobadas; campos y error visibles, viewport y estilos fluidos para ancho de 360px comprobados en el HTML/CSS.
  
  ## Hallazgos, decisiones y pendientes
  
  - `pytest -q` → no inició las pruebas: el plugin global `pytest_playwright` falló al importar `greenlet` (no instalado).
  - `pytest -q -p no:playwright` → el proceso no resolvió `hootsitp`; el entorno requiere `PYTHONPATH=.` al invocar pytest.
  - `PYTHONPATH=. pytest -q -p no:playwright` → **32 passed**. Se desactivó solo el plugin Playwright externo no usado por esta suite.
  - La cookie usa la sesión firmada de Flask compartida entre rutas web y API, conforme al contrato DEC-01 del ticket. El cargador crea el blueprint API y busca módulos opcionales en cada registro de app para soportar módulos agregados posteriormente.
  - CA-5 se verificó con la estructura fluida del formulario; no se ejecutó un navegador real a 360px.
  - `docs/` no se modificó según la instrucción del ticket.
- Revisión: pendiente del usuario

### [S001-T5] API REST de usuarios (/api/v1/users) solo para admin
- Agente: codex · 2026-12-29
- Implementación: hootsitp/api/users.py, tests/test_api_users.py
- Evidencia: `python3 -m pytest -p no:playwright -q` → exit 0 en la rama del ticket y en la del grupo
- Reporte del agente:
  # Reporte S001-T5
  
  - [CA-1] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_users.py` → cubierto por `test_users_endpoints_require_admin_and_do_not_mutate_for_operator`; sin sesión se observó 401 en GET/POST/PATCH y con operador 403 en los tres, sin crear ni modificar usuarios.
  - [CA-2] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_users.py` → cubierto por `test_admin_creates_user_with_bcrypt_hash_and_duplicate_email_conflicts` y `test_create_user_validates_required_fields_and_password`; creación 201 con hash bcrypt verificable y respuesta sin `password_hash`, email duplicado 409, datos requeridos/contraseña inválida/rol inválido 400.
  - [CA-3] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_users.py` → cubierto por `test_list_users_excludes_password_hash`; lista 200 y sin `password_hash`.
  - [CA-4] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_users.py` → cubierto por `test_patch_user_updates_fields_validates_and_returns_404`; actualiza nombre/rol/active, valida entradas con 400 y responde 404 si el usuario no existe.
  
  ## Hallazgos, decisiones y pendientes
  
  - El registro automático de `hootsitp.api` ya descubre `users.py`; no fue necesario modificar el factory.
  - Las respuestas usan una lista explícita de campos (`id`, `name`, `email`, `role`, `active`) para excluir `password_hash`.
  - Se ejecutó `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q` → **37 passed in 3.73s**, exit 0.
  - El comando literal `pytest -q` falló antes de recopilar pruebas: el plugin global `pytest_playwright` no pudo importar `greenlet` (`ModuleNotFoundError`). No se añadió ninguna dependencia.
  - `docs/` no se modificó según la instrucción específica del ticket.
- Revisión: pendiente del usuario

### [S001-T6] API REST de ubicaciones (/api/v1/locations) con baja lógica
- Agente: opencode · 2026-12-29
- Implementación: hootsitp/api/locations.py, tests/test_api_locations.py
- Evidencia: `python3 -m pytest -p no:playwright -q` → exit 0 en la rama del ticket y en la del grupo
- Reporte del agente:
  # Reporte S001-T6 — API REST de ubicaciones (/api/v1/locations)
  
  - [CA-1] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_locations.py -k "list_locations"` → 4 passed (incluye parametrización admin/operador): `GET /api/v1/locations` devuelve `401` sin sesión, `200` para admin y operador, devuelve solo activas por defecto, filtra `active=true|false` y responde `400` con valor inválido.
  - [CA-2] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_locations.py -k "create_location"` → 11 passed: `POST /api/v1/locations` responde `401` sin sesión, `403` para operador sin crear registros, valida `name` obligatorio y tipos de `area`/`description` (`400`), crea con `201` y responde `409` ante nombre duplicado.
  - [CA-3] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_locations.py -k "update_location"` → 14 passed: `PATCH /api/v1/locations/<id>` responde `401` sin sesión, `403` para operador, `404` si no existe, `409` si el nombre duplica otra ubicación, `400` con datos inválidos y `200` al editar `name`, `area`, `description` y `active` (baja lógica conservando el registro).
  - [Verificación] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_locations.py` → `29 passed in 8.82s` (exit 0).
  - [Verificación global] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q` → `61 passed in 10.89s` (exit 0).
  - [Integridad] `git diff --check` → sin errores; cambios solo en `hootsitp/api/locations.py` y `tests/test_api_locations.py` (más este reporte).
  
  ## Hallazgos, decisiones y pendientes
  
  - El comando literal `pytest -q` falla antes de recolectar pruebas porque el plugin global `pytest-playwright` intenta importar `greenlet` y este entorno no lo tiene (`ModuleNotFoundError`). No se modificó el entorno ni se añadieron dependencias; se ejecutó la suite completa y la del ticket con `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q`, ambas en verde (exit 0).
  - Decisiones de implementación: `GET /locations` usa `@login_required` y por defecto filtra `active=true`; `POST` y `PATCH` usan `@roles_required("admin")`. Los errores usan `error_response` con códigos uniformes `bad_request`/`not_found`/`conflict` y detalles opcionales de campo. Se rechazan campos desconocidos y tipos inválidos con `400`, y se admite `null` para `area`/`description` en `PATCH`. La unicidad de `name` se valida en consulta y se captura `IntegrityError` como respaldo ante concurrencia.
  - `docs/arquitectura.md` no se modificó por la regla explícita de no tocar `docs/`; queda pendiente actualizarla en un cambio autorizado si corresponde.
  - No se hizo commit, push ni cambio de rama.
- Revisión: pendiente del usuario

### [S001-T7] API REST de categorías base (/api/v1/categories)
- Agente: codex · 2026-12-29
- Implementación: hootsitp/api/categories.py, tests/test_api_categories.py
- Evidencia: `python3 -m pytest -p no:playwright -q` → exit 0 en la rama del ticket y en la del grupo
- Reporte del agente:
  # Reporte S001-T7
  
  [CA-1] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_api_categories.py` → 26 passed; incluye 401 sin sesión, acceso de admin/operador, `fields`, filtros `kind`/`active` y sus entradas inválidas.
  [CA-2] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_api_categories.py` → 26 passed; cubre 401, 403, validación 400, alta 201 y duplicado 409.
  [CA-3] `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_api_categories.py` → 26 passed; cubre 401, 403, actualización de nombre, baja lógica, 400, 404 y duplicado 409.
  
  ## Hallazgos, decisiones y pendientes
  
  - `hootsitp/api/__init__.py` registra automáticamente el módulo `categories` cuando existe, por lo que no fue necesario editar el registro de API.
  - `GET /categories` devuelve categorías activas por defecto, siguiendo el patrón existente de `GET /locations`; `active=false` permite consultar inactivas.
  - La serialización de `fields` incluye sus propiedades y devuelve `[]` cuando no hay campos.
  - `pytest -q` literal no arrancó: el plugin global `pytest_playwright` falló al importar `greenlet` (`ModuleNotFoundError`).
  - Verificación ejecutable: `PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q` → 92 passed en 20.51s. El autoload se desactivó para esquivar el plugin de entorno; no se añadieron dependencias.
  - No se modificó `docs/` según la instrucción explícita del ticket. No quedan pendientes de implementación dentro del alcance de S001-T7.
- Revisión: pendiente del usuario

### [S001-T8] API REST de artículos (/api/v1/items) con filtros, paginación y baja lógica
- Agente: codex · 2026-12-29
- Implementación: hootsitp/api/items.py, tests/test_api_items.py
- Evidencia: `python3 -m pytest -p no:playwright -q` → exit 0 en la rama del ticket y en la del grupo
- Reporte del agente:
  # Reporte S001-T8
  
  - [CA-1] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=. python3 -m pytest -q tests/test_api_items.py` → pasó; validó alta con defaults (`stock=0`, `status=activo`, `attributes={}`), precio negativo y referencias ausentes (9 passed antes de ampliar caso; suite final incluye precio string inválido).
  - [CA-2] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=. python3 -m pytest -q` → pasó; filtros `kind`, `category_id`, `location_id`, `status`, búsqueda insensible a mayúsculas y paginación exacta comprobados; `page_size=101` y `page` inválido devuelven 400 (102 passed).
  - [CA-3] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=. python3 -m pytest -q` → pasó; PATCH cambia campos, attributes y active, rechaza `stock` con 400 y conserva la fila (102 passed).
  - [CA-4] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=. python3 -m pytest -q` → pasó; el artículo inactivo se omite del listado default y sigue accesible por ID; `active=false` lo incluye (102 passed).
  
  ## Hallazgos, decisiones y pendientes
  
  - La suite completa terminó con `102 passed in 23.61s` usando autoload de plugins externos desactivado y `PYTHONPATH=.`.
  - El `pytest -q` directo no pudo iniciar porque un plugin global `pytest-playwright` importa `greenlet`, que no está instalado. No se agregó ninguna dependencia; se ejecutó la suite mediante el comando anterior.
  - El contrato de este ticket solo pide que `attributes` sea un objeto JSON; la validación de campos dinámicos por categoría descrita en ESC-003 de la spec no se añadió al alcance de S001-T8.
  - `git diff --check` terminó sin errores. No se modificaron archivos de `docs/`.
- Revisión: pendiente del usuario

### [S001-T9] Movimientos de mercancía (in/out) transaccionales con bloqueo de fila
- Agente: codex · 2026-12-29
- Implementación: hootsitp/api/movements.py, hootsitp/services/__init__.py, hootsitp/services/movements.py, tests/test_api_movements.py
- Evidencia: `python3 -m pytest -p no:playwright -q` → exit 0 en la rama del ticket y en la del grupo
- Reporte del agente:
  # Reporte S001-T9
  
  [CA-1] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_movements.py` → validación de tipo, cantidad positiva entera (incluye `bool` y `float`), motivo y ubicación: cubiertos; ubicación inexistente devuelve `404`; archivo completo: 10 passed, 1 skipped.
  [CA-2] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_movements.py::test_merchandise_in_out_and_paginated_history` → entrada 10 y salida 4, stock 6 e historial cronológico paginado con usuario, fecha, ubicación y motivo: passed.
  [CA-3] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_movements.py::test_insufficient_stock_rolls_back_without_history` → salida mayor al stock devuelve `409`/`stock_insufficient`, conserva stock 6 y no inserta movimiento: passed.
  [CA-4] `rg -n "with_for_update|test_concurrent_withdrawals" hootsitp/services/movements.py tests/test_api_movements.py` → servicio usa `.with_for_update()` y existe prueba ESC-009; la prueba PostgreSQL se saltó porque `TEST_DATABASE_URL` no está configurada.
  [CA-5] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_api_movements.py::test_location_not_found_and_enser_rejected` → movimiento sobre `enser` devuelve `400`: passed.
  
  ## Hallazgos, decisiones y pendientes
  
  - Suite completa: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q` → `112 passed, 1 skipped`.
  - `git diff --check` → sin errores.
  - `pytest -q` directo no pudo iniciar: un plugin global `pytest-playwright` falla al importar porque falta `greenlet`. Se ejecutó la suite con autoload de plugins externos desactivado; no se añadió ninguna dependencia.
  - Pendiente verificar ESC-009 en PostgreSQL configurando `TEST_DATABASE_URL`; el entorno usado solo permitió la verificación SQLite.
  - No se modificó `docs/` conforme al alcance indicado.
- Revisión: pendiente del usuario

### [S001-BUG1] D-001: PATCH /items permite editar status y category_id fuera del contrato editable
- Agente: codex · 2026-12-29
- Implementación: hootsitp/api/items.py, tests/test_sprint001_tester.py
- Evidencia: `python3 -m pytest -p no:playwright -q` → exit 0 en la rama del ticket y en la del grupo
- Reporte del agente:
  [CA-1] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_sprint001_tester.py::test_defect_d001_patch_restricted_to_spec_fields` → pasó (1 passed); sin xfail.
  [CA-1] `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q` → pasó (155 passed, 2 skipped).
  
  Hallazgos: el allowlist de PATCH heredaba campos de creación, incluyendo `status`, `category_id`, `location_id` y `responsible_id`; por eso aceptaba cambios fuera del contrato editable. La prueba desmarcada reprodujo inicialmente el fallo (`200` en vez de `400`).
  Decisiones: PATCH ahora permite únicamente `name`, `price`, `serial_number`, `manufacturer`, `description`, `attributes` y `active`. Se retiró la marca xfail del test D-001.
  Pendientes: ninguno. Se usó `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` porque el autoload ambiental de pytest intentaba cargar `pytest-playwright`, cuya dependencia `greenlet` no está instalada.
- Revisión: pendiente del usuario

## 8. Guía de pruebas
- Comando de la suite unitaria/integración rápida: `pytest -q` (usa `/usr/bin/python3` con `sqlite:///:memory:`).
- Prueba real sobre PostgreSQL (incluye `ESC-009` concurrente y columna `JSONB`): exportar `TEST_DATABASE_URL=postgresql+psycopg2://...` y ejecutar `pytest -q`.
- Verificación manual de contenedores (después de `S001-T2`): copiar `.env.example` a `.env`, completar credenciales, ejecutar `docker compose up --build`, comprobar `GET /health` y reinicio con persistencia del volumen `pgdata`.

## 9. Cierre
- **SP planificados y terminados:** 29/29 SP (9/9 tickets en 3 grupos: `S001-G1`, `S001-G2`, `S001-G3`).
- **Verificación final:** `python3 -m pytest -p no:playwright -q` → `112 passed, 1 skipped in 26.84s` (el test omitido es `ESC-009` de concurrencia real en PostgreSQL, pendiente de ejecutar con `TEST_DATABASE_URL`).
- **Cambios de arquitectura:** se unificó la aplicación bajo el paquete `hootsitp/` (`create_app`), con `wsgi.py`, `auth/`, `api/` (`/api/v1/*`), `services/movements.py` y `models/` sobre SQLAlchemy único (`hootsitp.extensions.db`); pendiente sincronizar `docs/arquitectura.md` en el cierre final.
- **Dependencias nuevas / modificadas en `requirements.txt`:** reemplazo de `mysqlclient` por `psycopg2-binary`; incorporación de `bcrypt`, `gunicorn` y `pytest`.
- **Despliegue:** `Dockerfile` y `docker-compose.yml` migrados a `postgres:16-alpine` con volumen `pgdata` y `.env.example`; falta verificación manual de `docker compose up --build`.
- **Deuda generada / pendiente:** `hootsip.dockerfile`, `pyproject.toml` (`requires-python = ">=3.14"`), purga de `.env` histórico en git (`64444bb`/`53cb778`) y funcionalidades de `docs/sprints.md` ("Sin planificar": `RF-004`, `RF-005`, `RF-008`, `RF-011`, `RNF-001`, `RNF-006`).
- **Lecciones:** desacoplar archivos por ticket permitió paralelizar `T2`/`T3` y `T5`/`T6`/`T7`; en los criterios de aceptación conviene evitar corchetes `[...]` literales porque `tickets.py` los interpreta como IDs de criterio.
