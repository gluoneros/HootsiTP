# Backlog — Sprint 003: Estabilización verificable y renovación de la interfaz web

<!-- mapa:inicio -->
## Mapa de progreso
**4/13 tickets · 16/55 SP**

- S003-G1 `████████` 3/3
- S003-G2 `███░░░░░` 1/3
- S003-G3 `░░░░░░░░` 0/4
- S003-G4 `░░░░░░░░` 0/3

**Siguiente acción:** S003-T5 CSRF en formularios web y reconciliación de controles de seguridad → 1. Escribir primero en `tests/test_web_csrf.py` los casos rojos de rechazo (`400`/`403`, sin mutación) y de aceptación con token para login y un `POST` por blueprint.
**Bloqueados:** ninguno
<!-- mapa:fin -->

**Proyecto:** HootsiTP
**Tipo de Sprint:** Híbrido (deuda técnica + seguridad + renovación de interfaz)
**Objetivo:** Estabilizar y hacer verificable el MVP (entorno reproducible, pruebas, documentación y seguridad) y renovar la interfaz web para que sea amigable, ágil, funcional y responsiva.
**Fechas:** 2026-12-30 → 2027-01-13 (2 semanas, 15 días hábiles)
**Capacidad Planificada:** 56 SP (planificados 55 SP; margen de 1 SP)
**Story Points Comprometidos:** 55 SP
**Referencias:** `docs/spec.md` · `docs/arquitectura.md` · `docs/brechas.md` · `docs/postmortem-sprint002.md` · `docs/documentacion-backlog-sprint003.md`
**Comando de pruebas:** `python3 -m pytest -q` · PostgreSQL real: `bash scripts/test-postgres.sh`

---

**Leyenda de Estado:**
- ⬜ : Pendiente (No iniciado)
- ⏳ : En Progreso
- ✅ : Completado
- 🚧 : Bloqueado

**Escala de Estimación (Fibonacci Modificado):** `1` · `2` · `3` · `5` · `8`

**Supuestos:**
- No existe `docs/historias_usuario.md`; se trabaja con requisitos y escenarios de `docs/spec.md` (mismo supuesto que Sprints 001 y 002). Crearlo o justificarlo entra en `S003-T4`.
- El Sprint 002 cerró con verificación independiente **NO CUMPLIDO** en DOD-1, DOD-2, DOD-6 y DOD-7 (`docs/documentacion-backlog-sprint002.md` §"Resultado de cierre independiente"); este sprint ataca exactamente esas brechas.
- Los agentes de ticket **no modifican `docs/`**: el coordinador aplica los cambios documentales al cerrar cada grupo (`DEC-02`).
- Las fechas, la capacidad (56 SP) y el alcance de 55 SP son preliminares hasta la aprobación del usuario (`DEC-01`).

---

## S003-G1 — Entorno reproducible y base de pruebas

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S003-T1 | Estrategia de pruebas SQLite/PostgreSQL sin ambigüedad | 3 | — | ✅ |
| S003-T2 | Arranque Docker reproducible en un comando | 5 | — | ✅ |
| S003-T3 | Prueba de carga RNF-001 reproducible | 3 | S003-T2 | ✅ |

**Criterios de Aceptación del Grupo:**
- [ ] `python3 -m pytest -q` y `bash scripts/test-postgres.sh` tienen un contrato de skips explícito y `ESC-009` se ejecuta en PostgreSQL sin omisiones.
- [ ] Un volumen PostgreSQL vacío se levanta con un solo comando y permite `/health`, login API/web y reinicio idempotente.
- [ ] La medición de carga RNF-001 se ejecuta con un solo comando y termina con `p95_ms < 500`.

### [S003-T1] Estrategia de pruebas SQLite/PostgreSQL sin ambigüedad
- Historia o requisito: RNF-001, A001-1, DOD-1 del Sprint 003
- Cambio: resolver los 2 skips de ESC-009 en SQLite y dejar un contrato explícito para `python3 -m pytest -q` y `bash scripts/test-postgres.sh`; actualizar `pytest.ini`, `tests/conftest.py`, los marcadores de `tests/test_api_movements.py` y `tests/test_sprint001_tester.py`, y `scripts/test-postgres.sh` si hace falta, sin debilitar ninguna prueba; el coordinador documenta el contrato en `docs/documentacion-backlog-sprint002.md` y `docs/arquitectura.md`.
- Archivos: modificar `pytest.ini` · modificar `tests/conftest.py` · modificar `tests/test_api_movements.py` · modificar `tests/test_sprint001_tester.py` · modificar `scripts/test-postgres.sh` · modificar `tests/test_test_tooling.py`
- Interfaces: recibe `pytest.ini` (`-p no:playwright`), fixtures de `tests/conftest.py` y los dos `skipif` de ESC-009 (`tests/test_api_movements.py:110-112`, `tests/test_sprint001_tester.py:729-732`); entrega un contrato único de marcador/fixture documentado en `tests/conftest.py` que decide si ESC-009 se ejecuta o se omite según el motor.
- Criterios de aceptación:
  - [x] [CA-1] `python3 -m pytest -q -rs` ejecuta todo lo compatible con SQLite y los skips que queden son exactamente los declarados por el contrato nuevo (ninguno sin justificar en la salida `-rs`); el contrato queda escrito en el docstring de `tests/conftest.py`.
  - [x] [CA-2] `bash scripts/test-postgres.sh` ejecuta ESC-009 en PostgreSQL real y termina con exit 0 y `0 skipped`.
  - [x] [CA-3] No se elimina ni debilita ninguna prueba de concurrencia: `test_concurrent_withdrawals_serialize_on_postgres` y el test ESC-009 de `tests/test_sprint001_tester.py` siguen existiendo y mantienen sus aserciones de `201`/`409` y stock final.
  - [x] [CA-4] `tests/test_test_tooling.py` verifica el contrato (marcador/fixture usado por ambos tests y que `scripts/test-postgres.sh` exporta `TEST_DATABASE_URL` antes de `python3 -m pytest -q`); `bash -n scripts/test-postgres.sh` sin errores.
- Pasos:
  - [x] 1. Reproducir los 2 skips con `python3 -m pytest -q -rs` y anotar qué condición los activa y si el conftest de SQLite puede cubrir ESC-009 (bloqueo de fila simulado) o si el skip se mantiene justificado; elegir una sola condición compartida para ambos tests.
  - [x] 2. Implementar el contrato en `tests/conftest.py` (marcador o fixture único) y reemplazar los dos `skipif` de `tests/test_api_movements.py` y `tests/test_sprint001_tester.py` por esa condición, sin tocar las aserciones.
  - [x] 3. Ajustar `pytest.ini` y `scripts/test-postgres.sh` si el contrato lo necesita (p. ej. marcador registrado), manteniendo `TEST_DATABASE_URL` y la limpieza con `trap`.
  - [x] 4. Ampliar `tests/test_test_tooling.py` con las comprobaciones de CA-4, ejecutar `python3 -m pytest -q` y, si hay Docker disponible, `bash scripts/test-postgres.sh`; registrar evidencia y los documentos que el coordinador debe actualizar.
- Verificación: `python3 -m pytest -q` → exit 0 (con la lista de skips del contrato, si queda alguno); `bash scripts/test-postgres.sh` → exit 0 y `0 skipped` con ESC-009 ejecutado.

### [S003-T2] Arranque Docker reproducible en un comando
- Historia o requisito: RNF-007, RNF-004, ESC-011, DOD-2 del Sprint 003
- Cambio: crear el script de arranque local `scripts/dev-up.sh` que genere un `.env` local seguro e ignorado a partir de `.env.example` si falta (sin versionar secretos), ejecute migraciones/bootstrap vía Compose y permita `docker compose down -v` más un arranque limpio; ajustar `docker-compose.yml` y `.env.example` si hace falta; el coordinador documenta el comando en `README.md`.
- Archivos: crear `scripts/dev-up.sh` · modificar `docker-compose.yml` · modificar `.env.example` · modificar `tests/test_config_files.py` · crear `tests/test_dev_up_script.py`
- Interfaces: recibe `docker-compose.yml` (variables obligatorias `${VAR:?…}` en `docker-compose.yml:7-11,23-25`), `.env.example` y `docker-entrypoint.sh`; entrega `bash scripts/dev-up.sh [--reset]`, que crea `.env` si no existe con credenciales locales aleatorias (incluido `SECRET_KEY`), levanta el stack con `docker compose up --build -d`, espera `/health` 200 e informa la URL.
- Criterios de aceptación:
  - [x] [CA-1] Sobre un volumen vacío (`docker compose down -v` o `--reset`), `bash scripts/dev-up.sh` deja el stack arrancado con migraciones y bootstrap aplicados, `GET /health` `200`, login API `200` y login web `200`/`302` con el admin generado.
  - [x] [CA-2] Un segundo `bash scripts/dev-up.sh` sin `--reset` conserva un único usuario admin (`ESC-011`) y no falla por existir ya `.env`.
  - [x] [CA-3] El `.env` generado queda cubierto por `.gitignore` (`.gitignore:134`) y el script no imprime ni fija secretos en el repositorio; si falta `docker` o `docker compose`, termina con exit distinto de 0 y un mensaje claro.
  - [x] [CA-4] `bash -n scripts/dev-up.sh` sin errores y `tests/test_dev_up_script.py` comprueba sintaxis, generación de `.env` en un directorio temporal, ausencia de credenciales fijas y el mensaje de error sin Docker; `tests/test_config_files.py` sigue en verde.
- Pasos:
  - [x] 1. Escribir `scripts/dev-up.sh` con `set -euo pipefail`: validar `docker`/`docker compose`, generar `.env` desde `.env.example` si falta sustituyendo placeholders por valores aleatorios locales (`POSTGRES_PASSWORD`, `SECRET_KEY`, `ADMIN_PASSWORD`), soportar `--reset` con `docker compose down -v` y esperar `/health`.
  - [x] 2. Ajustar `docker-compose.yml` y `.env.example` solo si hace falta para el script (mantener `${VAR:?…}` y placeholders no reales) y verificar `docker compose config --quiet` con un `.env` temporal.
  - [x] 3. Crear `tests/test_dev_up_script.py` y ampliar `tests/test_config_files.py` para cubrir CA-3/CA-4 sin requerir Docker.
  - [x] 4. Ejecutar la prueba real (`docker compose down -v && bash scripts/dev-up.sh`, luego segundo arranque), comprobar `/health` y login API/web, y ejecutar `python3 -m pytest -q`; registrar evidencia y las líneas de README que el coordinador debe añadir.
- Verificación: `bash scripts/dev-up.sh` → stack healthy, `/health` 200, login API/web 200 y segundo arranque con un único admin; `python3 -m pytest -q` → exit 0.

### [S003-T3] Prueba de carga RNF-001 reproducible
- Historia o requisito: RNF-001, DOD-3 del Sprint 003, A001-1
- Cambio: hacer que la prueba de carga no falle por `DATABASE_URL`; añadir el wrapper `scripts/run-load-test.sh` que ejecute la siembra y la medición contra el stack PostgreSQL/Compose con el comando documentado; ajustar `scripts/load_test_items.py` solo si es necesario (p. ej. resolver la URL de siembra desde el contenedor); el coordinador actualiza `docs/resultados-carga-sprint002.md` o crea el de Sprint 003.
- Archivos: crear `scripts/run-load-test.sh` · modificar `scripts/load_test_items.py` · modificar `tests/test_load_test_script.py`
- Interfaces: recibe `scripts/load_test_items.py` (`--base-url`, `--items`, `--users`, `--requests`, `--max-p95-ms`, `--database-url`; `scripts/load_test_items.py:264-277`) y el stack de S003-T2; entrega `bash scripts/run-load-test.sh [--base-url URL]`, que obtiene `DATABASE_URL` del entorno o del `.env` local sin exportarla a mano y ejecuta 50.000 artículos, 50 usuarios y 1.000 peticiones.
- Criterios de aceptación:
  - [x] [CA-1] `bash scripts/run-load-test.sh` termina con exit 0 contra el stack Compose y muestra `p95_ms < 500` sin exportar variables manualmente; el exit 1 por umbral y el exit 2 por configuración se conservan.
  - [x] [CA-2] El script falla con exit distinto de 0 y mensaje claro si la app no responde en `--base-url` o falta `docker`/`DATABASE_URL`, sin imprimir la contraseña de la base.
  - [x] [CA-3] `bash -n scripts/run-load-test.sh` sin errores y `tests/test_load_test_script.py` valida el wrapper (sintaxis, uso de `--max-p95-ms 500`, umbral y que no fija credenciales) sin necesitar PostgreSQL ni red.
- Pasos:
  - [x] 1. Reproducir el fallo actual: ejecutar el comando documentado de T13 del Sprint 002 y confirmar el exit 2 `DATABASE_URL (or --database-url) is required unless --skip-seed`.
  - [x] 2. Crear `scripts/run-load-test.sh` que lea `DATABASE_URL` del entorno o de `.env`, compruebe el stack y llame a `python3 scripts/load_test_items.py --base-url … --items 50000 --users 50 --requests 1000 --max-p95-ms 500`; ajustar `scripts/load_test_items.py` solo si la siembra necesita un cambio real.
  - [x] 3. Ampliar `tests/test_load_test_script.py` con las comprobaciones de CA-3 y ejecutar `python3 -m pytest tests/test_load_test_script.py -q`.
  - [x] 4. Ejecutar la medición real contra el stack, registrar n, p50, p95 y max, y pasar al coordinador los datos para los documentos de resultados.
- Verificación: `bash scripts/run-load-test.sh` → `p95_ms < 500` y exit 0; `python3 -m pytest tests/test_load_test_script.py -q` → exit 0.

---

## S003-G2 — Documentación, seguridad y operación

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S003-T4 | Reconciliación documental y check_docs en verde | 5 | — | ✅ |
| S003-T5 | CSRF en formularios web y reconciliación de controles de seguridad | 3 | — | ⬜ |
| S003-T6 | Backups y retención PostgreSQL documentados y probados | 3 | S003-T2 | ⬜ |

**Criterios de Aceptación del Grupo:**
- [ ] `bash scripts/check-docs.sh` sale 0 y `python3 .agent/documentacion/scripts/check_docs.py .` devuelve `OK` sin observaciones.
- [ ] Ningún `POST` web muta datos sin token CSRF válido y la API `/api/v1` no se rompe.
- [ ] Existen y funcionan scripts de backup/restore con retención y procedimiento documentado.

### [S003-T4] Reconciliación documental y check_docs en verde
- Historia o requisito: A001-4, DOD-4 del Sprint 003, deuda documental detectada por `check_docs.py`
- Cambio: dejar `check_docs.py` en 0 observaciones (crear `docs/historias_usuario.md` o justificar el supuesto canónico, corregir citas obsoletas de `docs/arquitectura.md`/`docs/brechas.md`, actualizar estado y recuentos 297/297 frente a 294, actualizar `docs/diagnostico-scout.md`, `docs/resultados-pruebas-sprint002.md` y README/arquitectura final). Añadir el wrapper `scripts/check-docs.sh` y la prueba de empaquetado. Los tickets de agente no pueden modificar `docs/`: el agente implementa el wrapper y los tests y registra en su reporte los cambios de `docs/` que el coordinador debe aplicar antes de cerrar el grupo.
- Archivos: crear `scripts/check-docs.sh` · modificar `tests/test_docs_packaging.py`
- Interfaces: recibe `.agent/documentacion/scripts/check_docs.py` (`Uso: check_docs.py CARPETA_DEL_PROYECTO`) y la raíz del repositorio; entrega `bash scripts/check-docs.sh` que ejecuta `python3 .agent/documentacion/scripts/check_docs.py .` desde la raíz y propaga su código de salida.
- Criterios de aceptación:
  - [x] [CA-1] `bash scripts/check-docs.sh` ejecuta `python3 .agent/documentacion/scripts/check_docs.py .` sobre la raíz del repositorio y devuelve exit 1 si hay observaciones y exit 0 solo con `OK`; el wrapper no oculta la salida de check_docs.
  - [x] [CA-2] `bash -n scripts/check-docs.sh` sin errores y `tests/test_docs_packaging.py` comprueba existencia, sintaxis, invocación a `check_docs.py .` y propagación del código de salida.
  - [x] [CA-3] El reporte del agente enumera las ediciones de `docs/` necesarias para que `python3 .agent/documentacion/scripts/check_docs.py .` salga 0 (historias de usuario o supuesto, citas fuera de rango de `docs/brechas.md`, recuentos de `docs/arquitectura.md:23`, estado de `docs/arquitectura.md:2`, `docs/diagnostico-scout.md` obsoleto, `docs/resultados-pruebas-sprint002.md`), que el coordinador aplica antes de cerrar G2.
- Pasos:
  - [x] 1. Ejecutar `python3 .agent/documentacion/scripts/check_docs.py .` y clasificar las 40 observaciones actuales (falta `docs/historias_usuario.md`, citas `no existe:` y `línea fuera de rango:`).
  - [x] 2. Crear `scripts/check-docs.sh` con `set -euo pipefail` que resuelva la raíz del repo, llame a `python3 .agent/documentacion/scripts/check_docs.py .` y propague el exit.
  - [x] 3. Ampliar `tests/test_docs_packaging.py` para cubrir CA-2 y redactar en el reporte la lista exacta de cambios de `docs/` para el coordinador (archivo, línea y corrección propuesta).
  - [x] 4. Ejecutar `bash scripts/check-docs.sh` y `python3 -m pytest tests/test_docs_packaging.py -q`; registrar el exit observado (1 mientras el coordinador no aplique los cambios) y el detalle de cada observación.
- Verificación: `bash scripts/check-docs.sh` → `OK: estructura, citas y cobertura correctas` sin observaciones tras los cambios del coordinador; `python3 -m pytest tests/test_docs_packaging.py -q` → exit 0.

### [S003-T5] CSRF en formularios web y reconciliación de controles de seguridad
- Historia o requisito: `docs/postmortem-sprint002.md` "Deuda y limitaciones"; `docs/seguridad-controles.md`; DOD-5 del Sprint 003
- Cambio: proteger todos los `POST` web con un token CSRF de sesión (helper, validación y campo `hidden` en las plantillas de login, artículos, movimientos, administración de categorías, ubicaciones y usuarios); añadir tests de aceptación y rechazo y comprobar que no rompe la API; el coordinador documenta los controles y excepciones en `docs/seguridad-controles.md` y `docs/arquitectura.md`.
- Archivos: modificar `hootsitp/web/` (helper y blueprints) · modificar `templates/` (formularios) · crear `tests/test_web_csrf.py` · modificar `tests/test_web_dashboard.py` · modificar `tests/test_web_items.py` · modificar `tests/test_web_movements.py` · modificar `tests/test_web_admin_categories.py` · modificar `tests/test_web_admin_locations_users.py`
- Interfaces: recibe las sesiones web (`hootsitp/web/auth.py`) y los blueprints `views.py`, `items.py`, `movements.py`, `admin_categories.py`, `admin_locations.py`, `admin_users.py`; entrega `csrf_token() -> str` y `validate_csrf_token(token: str | None) -> bool` (o decorador equivalente) en un módulo de `hootsitp/web/`, y el campo `csrf_token` en todos los `<form method="post">`.
- TDD: sí
- Criterios de aceptación:
  - [ ] [CA-1] Todo `POST` web (login, `POST /logout`, artículos, movimientos, `/admin/categories*`, `/admin/locations*`, `/admin/users*`) sin token o con token inválido responde `400` o `403` sin mutar la base de datos; el estado de sesión y los datos quedan intactos.
  - [ ] [CA-2] Con el token válido emitido para la sesión actual el comportamiento es el de hoy (`302`/`303` o `200` en error de validación) y los flujos de `tests/test_mvp_e2e.py` siguen pasando con los tokens enviados.
  - [ ] [CA-3] El token no se registra en logs ni viaja en la URL; la API `/api/v1` no exige CSRF y su suite sigue en verde.
  - [ ] [CA-4] `tests/test_web_csrf.py` cubre el login y al menos un `POST` de cada blueprint web protegido en ambos sentidos (rechazo y aceptación), y los tests web existentes que envían formularios incluyen el token.
- Pasos:
  - [ ] 1. Escribir primero en `tests/test_web_csrf.py` los casos rojos de rechazo (`400`/`403`, sin mutación) y de aceptación con token para login y un `POST` por blueprint.
  - [ ] 2. Implementar el helper (generación con `secrets.token_urlsafe` guardado en sesión y comparación con `hmac.compare_digest`) y la validación en un único punto reutilizado por los blueprints.
  - [ ] 3. Añadir el campo oculto `csrf_token` a todas las plantillas con formularios `POST` y actualizar los tests web existentes que envían formularios sin token.
  - [ ] 4. Ejecutar `python3 -m pytest tests/test_web_csrf.py -q`, `python3 -m pytest tests/test_mvp_e2e.py -q` y la suite completa; documentar en el reporte los controles y excepciones para el coordinador.
- Verificación: `python3 -m pytest tests/test_web_csrf.py -q` → exit 0; `python3 -m pytest -q` → exit 0.

### [S003-T6] Backups y retención PostgreSQL documentados y probados
- Historia o requisito: `docs/spec.md` §10 (pregunta abierta de backup/retención), `docs/postmortem-sprint002.md` "Acciones posteriores" 3, DOD-7 del Sprint 003
- Cambio: crear los scripts de backup, restore y retención `scripts/backup-postgres.sh` y `scripts/restore-postgres.sh` usando `pg_dump`/`psql` con credenciales del entorno y sin secretos hardcodeados; el coordinador documenta el procedimiento y la retención; probar sintaxis y, si Docker está disponible, dump y restore reales.
- Archivos: crear `scripts/backup-postgres.sh` · crear `scripts/restore-postgres.sh` · crear `tests/test_backup_scripts.py`
- Interfaces: recibe `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`/`POSTGRES_PORT` (o `DATABASE_URL`) del entorno; entrega `bash scripts/backup-postgres.sh [--output-dir DIR] [--retention-days N]` (por defecto `backups/`, 7 días) y `bash scripts/restore-postgres.sh ARCHIVO`, ambos con `set -euo pipefail` y sin imprimir contraseñas.
- Criterios de aceptación:
  - [ ] [CA-1] `bash -n` sin errores en ambos scripts; sin credenciales o sin `pg_dump`/`psql` disponibles salen con exit distinto de 0 y mensaje claro; ninguna salida ni argumento contiene la contraseña.
  - [ ] [CA-2] `scripts/backup-postgres.sh` genera un dump no vacío de la base indicada y aplica la retención de N días borrando solo los dumps con antigüedad mayor a N, sin tocar otros archivos del directorio.
  - [ ] [CA-3] `scripts/restore-postgres.sh` restaura esquema y datos sobre una base PostgreSQL vacía o efímera (contenedor de `scripts/test-postgres.sh` o equivalente) y la app queda operativa contra los datos restaurados.
  - [ ] [CA-4] `tests/test_backup_scripts.py` cubre sintaxis, ausencia de credenciales fijas, uso de `pg_dump`/`psql`, valores por defecto de retención y el mensaje de error sin herramientas, sin necesitar Docker.
- Pasos:
  - [ ] 1. Crear `scripts/backup-postgres.sh` con comprobaciones de entorno, dump en formato custom o SQL (`pg_dump` dentro de `docker compose exec` o contra el host) y bucle de retención sobre `*.dump`/`*.sql` por `mtime`.
  - [ ] 2. Crear `scripts/restore-postgres.sh` que valide el archivo recibido, ejecute `psql`/`pg_restore` sobre la base destino y verifique al final que existen las tablas esperadas.
  - [ ] 3. Crear `tests/test_backup_scripts.py` con las comprobaciones de CA-4.
  - [ ] 4. Probar sintaxis y, si Docker está disponible, ejecutar dump y restore contra el PostgreSQL de `scripts/test-postgres.sh`; registrar salida (sin secretos) y el procedimiento que el coordinador debe documentar (`docs/arquitectura.md` y guía de operación).
- Verificación: `bash -n scripts/backup-postgres.sh` y `python3 -m pytest tests/test_backup_scripts.py -q` → exit 0; `bash scripts/backup-postgres.sh` + `bash scripts/restore-postgres.sh <dump>` contra PostgreSQL efímero → dump no vacío y restauración correcta.

---

## S003-G3 — Renovación de la interfaz web

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S003-T7 | Sistema visual, layout base y login | 5 | S003-T5 | ⬜ |
| S003-T8 | Dashboard con KPIs, acciones rápidas y filtros amigables | 5 | S003-T7 | ⬜ |
| S003-T9 | Experiencia de artículos y movimientos renovada | 5 | S003-T7, S003-T8 | ⬜ |
| S003-T10 | Administración web consistente y amigable | 5 | S003-T7, S003-T5 | ⬜ |

**Criterios de Aceptación del Grupo:**
- [ ] Login, dashboard, artículos, movimientos y administración usan el mismo sistema visual sin CDN y sin estilos embebidos duplicados.
- [ ] Los formularios siguen siendo accesibles, con etiquetas asociadas y errores visibles, y envían el token CSRF de S003-T5.
- [ ] Ninguna pantalla rompe el contrato de rutas, permisos ni los criterios de `S002` (ESC-001 a ESC-011).

### [S003-T7] Sistema visual, layout base y login
- Historia o requisito: RNF-006, RF-011, DOD-6 del Sprint 003
- Cambio: renovar `static/css/app.css` con tokens (color, tipografía, espaciado, radios, sombras, foco), componentes reutilizables (botones, cards, badges, alerts, formularios, tablas, navegación), layout base con navegación clara y responsive, y `templates/login.html` con estilos del sistema; sin CDN externo obligatorio y con JavaScript local progresivo solo si aporta, sin dependencias nuevas; conservar accesibilidad y las guardas de `tests/test_responsive.py`.
- Archivos: modificar `static/css/app.css` · modificar `templates/base.html` · modificar `templates/login.html` · crear `templates/_macros.html` · crear `tests/test_web_layout.py` · modificar `tests/test_auth.py`
- Interfaces: recibe `static/css/app.css` (156 líneas), `templates/base.html` y `templates/login.html`; entrega variables CSS en `:root` y macros Jinja reutilizables en `templates/_macros.html` (al menos badge, campo de formulario con etiqueta y error, alerta) que consumirán S003-T8, S003-T9 y S003-T10.
- Criterios de aceptación:
  - [ ] [CA-1] `login` y `base.html` usan las clases del sistema visual definido en `static/css/app.css` (tokens y componentes) sin estilos embebidos duplicados y sin recursos `http(s)://` externos en el HTML renderizado.
  - [ ] [CA-2] La navegación es responsive y accesible: enlaces con texto o `aria-label`, `:focus-visible` definido en el CSS, contraste suficiente y contenedores fluidos; se conservan los atributos exigidos por `tests/test_auth.py` y `tests/test_responsive.py` (`viewport`, `max-width`, `width: 100%`).
  - [ ] [CA-3] `tests/test_web_layout.py` verifica que el CSS contiene los tokens/componentes (`:root`, `.card`, `.badge`, `.btn`, `.alert`, `:focus-visible`) y que `/login` y `/` renderizan sin CDN externo ni estilos embebidos duplicados.
  - [ ] [CA-4] `python3 -m pytest tests/test_web_layout.py tests/test_auth.py tests/test_responsive.py -q` → exit 0 y la suite completa sigue en verde.
- Pasos:
  - [ ] 1. Reescribir `static/css/app.css` con tokens en `:root` y componentes (botones, cards, badges, alerts, formularios, tablas, navegación, foco visible, media queries móvil/tablet/escritorio).
  - [ ] 2. Crear `templates/_macros.html` y actualizar `templates/base.html` y `templates/login.html` para usar el sistema y las macros, conservando los atributos exigidos por los tests previos.
  - [ ] 3. Crear `tests/test_web_layout.py` con las comprobaciones de CA-1 a CA-3 y ajustar `tests/test_auth.py` solo si el marcado cambia sin perder sus aserciones.
  - [ ] 4. Ejecutar la verificación del ticket y la suite completa; registrar evidencia.
- Verificación: `python3 -m pytest tests/test_web_layout.py tests/test_auth.py tests/test_responsive.py -q` → exit 0; `python3 -m pytest -q` → exit 0.

### [S003-T8] Dashboard con KPIs, acciones rápidas y filtros amigables
- Historia o requisito: RF-010, RF-011, RNF-006, DOD-6 del Sprint 003
- Cambio: rediseñar `templates/dashboard.html` con tarjetas de resumen (mercancía, enseres, stock y estados), acciones rápidas, filtros con selects reales de categorías, ubicaciones y estados y búsqueda clara, tablas con nombres, enlaces y estados visuales y estados vacíos; ampliar el contexto en `hootsitp/web/views.py` y `hootsitp/services/reports.py` para las opciones de filtro sin romper la API ni los tests existentes.
- Archivos: modificar `templates/dashboard.html` · modificar `hootsitp/web/views.py` · modificar `hootsitp/services/reports.py` · modificar `tests/test_web_dashboard.py` · crear `tests/test_web_dashboard_ui.py`
- Interfaces: recibe `build_dashboard_context(args: dict) -> dict` de S002-T7 y las macros de S003-T7; entrega las claves adicionales `filter_options` (`categories`, `locations`, `statuses`) en el contexto del dashboard y el filtrado por `category_id`/`location_id`/`status` aceptando id y nombre sin cambiar la API `/api/v1`.
- Criterios de aceptación:
  - [ ] [CA-1] Los filtros de categoría, ubicación y estado se renderizan como `select` poblados desde la base y funcionan con id y con nombre; los totales globales del resumen no cambian al aplicar filtros.
  - [ ] [CA-2] La paginación conserva todos los filtros aplicados y los filtros inválidos siguen devolviendo `400` visible sin romper el render.
  - [ ] [CA-3] El dashboard renderiza KPIs de mercancía/enseres/stock/estados, acciones rápidas (alta de artículo, administración si es `admin`), badges de tipo y estado y estado vacío cuando no hay artículos.
  - [ ] [CA-4] `tests/test_web_dashboard.py` sigue en verde, `tests/test_web_dashboard_ui.py` verifica el contrato visual y la API `/api/v1` no cambia.
- Pasos:
  - [ ] 1. Ampliar `build_dashboard_context`/`views.py` con `filter_options` y resolución de filtros por id o nombre, manteniendo intactos los totales globales y los errores `400`.
  - [ ] 2. Rediseñar `templates/dashboard.html` con las macros de S003-T7: KPIs, acciones rápidas, formulario de filtros con selects y búsqueda, tabla con enlaces/badges y estados vacíos.
  - [ ] 3. Crear `tests/test_web_dashboard_ui.py` y ampliar `tests/test_web_dashboard.py` con los casos de filtros por nombre, paginación con filtros y estado vacío.
  - [ ] 4. Ejecutar `python3 -m pytest tests/test_web_dashboard.py tests/test_web_dashboard_ui.py -q` y la suite completa; registrar evidencia.
- Verificación: `python3 -m pytest tests/test_web_dashboard.py tests/test_web_dashboard_ui.py -q` → exit 0; `python3 -m pytest -q` → exit 0.

### [S003-T9] Experiencia de artículos y movimientos renovada
- Historia o requisito: RF-003, RF-004, RF-005, RF-006, RF-007, RF-008, RNF-006, DOD-6 del Sprint 003
- Cambio: rediseñar `templates/items/list.html`, `templates/items/form.html`, `templates/items/detail.html` y `templates/items/movements.html` con jerarquía visual, breadcrumbs y acciones, badges de tipo/estado, formularios en secciones con ayudas y errores visibles, confirmación de la baja lógica, detalle en tarjetas e historial legible; ajustar `hootsitp/web/items.py` y `hootsitp/web/movements.py` solo si el contexto lo requiere; mantener el CSRF de S003-T5, las rutas y los permisos.
- Archivos: modificar `templates/items/list.html` · modificar `templates/items/form.html` · modificar `templates/items/detail.html` · modificar `templates/items/movements.html` · modificar `hootsitp/web/items.py` · modificar `hootsitp/web/movements.py` · modificar `tests/test_web_items.py` · modificar `tests/test_web_movements.py` · crear `tests/test_web_items_ui.py`
- Interfaces: recibe las plantillas y blueprints de S002-T8/S002-T9, las macros de S003-T7 y la protección CSRF de S003-T5; entrega las cuatro pantallas renovadas sin cambiar rutas, métodos, permisos ni el contrato de errores (`400`/`404`/`409`).
- Criterios de aceptación:
  - [ ] [CA-1] Las cuatro pantallas usan las clases y macros del sistema visual, extienden `base.html` y conservan rutas, permisos y el campo `csrf_token` en cada formulario `POST`.
  - [ ] [CA-2] Los formularios mantienen etiquetas asociadas, ayudas y errores visibles, los cinco tipos de atributo dinámico siguen renderizándose y los campos inactivos siguen ocultos en el alta y visibles en el detalle (`ESC-004`).
  - [ ] [CA-3] El historial de movimientos y los errores `409`/`400` se muestran de forma legible, la baja lógica pide confirmación explícita y las tablas muestran badges de tipo/estado y estado vacío.
  - [ ] [CA-4] `tests/test_web_items.py`, `tests/test_web_movements.py` y `tests/test_mvp_e2e.py` siguen en verde sin cambios de contrato.
- Pasos:
  - [ ] 1. Renovar `templates/items/list.html` y `templates/items/detail.html` con filtros, tabla, badges, breadcrumbs, tarjetas y estado vacío.
  - [ ] 2. Renovar `templates/items/form.html` y `templates/items/movements.html` con secciones, ayudas, errores visibles, confirmación de baja y historial legible; ajustar los blueprints solo si falta contexto.
  - [ ] 3. Crear `tests/test_web_items_ui.py` y ajustar `tests/test_web_items.py`/`tests/test_web_movements.py` si el marcado cambia sin perder aserciones.
  - [ ] 4. Ejecutar la verificación del ticket y la suite completa; registrar evidencia.
- Verificación: `python3 -m pytest tests/test_web_items.py tests/test_web_movements.py tests/test_mvp_e2e.py -q` → exit 0; `python3 -m pytest -q` → exit 0.

### [S003-T10] Administración web consistente y amigable
- Historia o requisito: RF-002, RF-003, RF-004, RNF-006, DOD-6 del Sprint 003
- Cambio: rediseñar `templates/admin/categories.html`, `templates/admin/locations.html` y `templates/admin/users.html` con secciones, tarjetas, tablas y acciones claras, formularios agrupados, estados activo/inactivo visibles, mensajes de error y éxito y navegación de administración; mantener RBAC, validaciones y el CSRF de S003-T5; ajustar `hootsitp/web/admin_*.py` solo si el contexto o las plantillas lo requieren.
- Archivos: modificar `templates/admin/categories.html` · modificar `templates/admin/locations.html` · modificar `templates/admin/users.html` · modificar `hootsitp/web/admin_categories.py` · modificar `hootsitp/web/admin_locations.py` · modificar `hootsitp/web/admin_users.py` · modificar `tests/test_web_admin_categories.py` · modificar `tests/test_web_admin_locations_users.py` · crear `tests/test_web_admin_ui.py`
- Interfaces: recibe plantillas y blueprints de S002-T10/S002-T11, las macros de S003-T7 y el CSRF de S003-T5; entrega las tres pantallas renovadas con badges activo/inactivo, mensajes de éxito y de error, conservando `roles_required("admin")` y las validaciones existentes.
- Criterios de aceptación:
  - [ ] [CA-1] La administración mantiene permisos (`operador` `403`, sin sesión `302` a `/login`), validaciones y ausencia total de `password_hash` en HTML y logs.
  - [ ] [CA-2] Las tres pantallas usan el sistema visual con tablas, badges de activo/inactivo, acciones agrupadas y navegación entre secciones de administración.
  - [ ] [CA-3] Los errores `400`/`409` se muestran conservando los datos introducidos, los mensajes de éxito son visibles y todos los formularios `POST` envían `csrf_token`.
  - [ ] [CA-4] `tests/test_web_admin_categories.py` y `tests/test_web_admin_locations_users.py` siguen en verde; `tests/test_web_admin_ui.py` cubre el contrato visual.
- Pasos:
  - [ ] 1. Renovar `templates/admin/categories.html` con secciones de categorías y campos, tablas con badges y formularios agrupados.
  - [ ] 2. Renovar `templates/admin/locations.html` y `templates/admin/users.html` con el mismo patrón, estados activo/inactivo y mensajes de error/éxito.
  - [ ] 3. Crear `tests/test_web_admin_ui.py` y ajustar los tests admin existentes si el marcado cambia sin perder aserciones.
  - [ ] 4. Ejecutar la verificación del ticket y la suite completa; registrar evidencia.
- Verificación: `python3 -m pytest tests/test_web_admin_categories.py tests/test_web_admin_locations_users.py tests/test_web_admin_ui.py -q` → exit 0; `python3 -m pytest -q` → exit 0.

---

## S003-G4 — Verificación visual, calidad y cierre de documentación

| ID | Título | SP | Dependencias | Estado |
|---|---|---|---|---|
| S003-T11 | Pruebas de interfaz, accesibilidad y regresión responsiva | 5 | S003-T7, S003-T8, S003-T9, S003-T10 | ⬜ |
| S003-T12 | Revisión visual 360/1280/1440 y resultados del sprint | 3 | S003-T11 | ⬜ |
| S003-T13 | CI y cierre documental del Sprint 003 | 5 | S003-T1, S003-T2, S003-T3, S003-T4, S003-T6 | ⬜ |

**Criterios de Aceptación del Grupo:**
- [ ] La suite protege el contrato visual, de accesibilidad y de responsividad y falla si se rompe un componente o una etiqueta.
- [ ] Existe evidencia honesta de la revisión a 360/1280/1440 (captura o checklist ejecutable).
- [ ] El repositorio tiene integración continua válida y `revisar`/`check_docs` quedan recomendados al coordinador para el cierre.

### [S003-T11] Pruebas de interfaz, accesibilidad y regresión responsiva
- Historia o requisito: RNF-006, DOD-6 del Sprint 003
- Cambio: ampliar `tests/test_responsive.py` y crear pruebas de render/HTML que verifiquen clases y componentes visuales, etiquetas asociadas a inputs, `aria-label`/roles donde aplique, foco y estados, ausencia de CDN, `viewport` y ausencia de anchos fijos mayores a 360px; cubrir login, dashboard, artículos, movimientos y administración con datos reales.
- Archivos: modificar `tests/test_responsive.py` · crear `tests/test_web_accessibility.py` · crear `tests/test_web_visual_contract.py`
- Interfaces: Ninguna.
- Criterios de aceptación:
  - [ ] [CA-1] `tests/test_web_accessibility.py` comprueba con datos reales que cada `input`, `select` y `textarea` de login, dashboard, alta/detalle/movimientos de artículo y las tres pantallas de administración tiene etiqueta asociada (`for`/`id` o `aria-label`) y que las acciones principales tienen texto o `aria-label`.
  - [ ] [CA-2] `tests/test_web_visual_contract.py` verifica el uso de componentes del sistema visual (`card`, `badge`, `alert`, `btn`), la ausencia de CDN y de estilos embebidos duplicados, y falla si se elimina un componente de una pantalla clave.
  - [ ] [CA-3] `tests/test_responsive.py` ampliado cubre 360/1280/1440: `viewport` en todas las pantallas, `box-sizing: border-box`, anchos fluidos y ausencia de anchos fijos mayores a 360px en `static/css/app.css`.
  - [ ] [CA-4] La suite completa (`python3 -m pytest -q`) queda en verde.
- Pasos:
  - [ ] 1. Ampliar `tests/test_responsive.py` con las comprobaciones de CA-3 sobre todas las pantallas clave.
  - [ ] 2. Crear `tests/test_web_accessibility.py` con un fixture que cree admin/operador, categoría, ubicación y artículo, y recorra las pantallas clave comprobando etiquetas y `aria-label`.
  - [ ] 3. Crear `tests/test_web_visual_contract.py` con las comprobaciones de CA-2 (clases, macros, ausencia de CDN y de `<style>` embebidos).
  - [ ] 4. Ejecutar `python3 -m pytest tests/test_responsive.py tests/test_web_accessibility.py tests/test_web_visual_contract.py -q` y la suite completa; registrar evidencia.
- Verificación: `python3 -m pytest tests/test_responsive.py tests/test_web_accessibility.py tests/test_web_visual_contract.py -q` → exit 0; `python3 -m pytest -q` → exit 0.

### [S003-T12] Revisión visual 360/1280/1440 y resultados del sprint
- Historia o requisito: RNF-006, DOD-6 del Sprint 003
- Cambio: ejecutar la aplicación y revisar login, dashboard, listado/alta/detalle de artículo, movimientos y administración a 360, 1280 y 1440 px; si hay navegador disponible usar captura o inspección real, y si no dejar checklist reproducible con evidencia honesta en `docs/resultados-pruebas-sprint003.md` (lo redacta el coordinador); crear el script/checklist de humo UI `scripts/ui-smoke.sh`.
- Archivos: crear `scripts/ui-smoke.sh` · crear `tests/test_ui_smoke_script.py`
- Interfaces: recibe la app servida en una URL base (`http://127.0.0.1:5000` por defecto) y credenciales de administrador por variables de entorno (`ADMIN_EMAIL`/`ADMIN_PASSWORD`); entrega `bash scripts/ui-smoke.sh [--base-url URL]`, que recorre las pantallas objetivo y devuelve exit 0 solo si todas responden lo esperado.
- Criterios de aceptación:
  - [ ] [CA-1] Con la app levantada y credenciales válidas, `bash scripts/ui-smoke.sh` recorre `/login`, `/`, `/items`, `/items/new`, detalle de artículo, movimientos y las pantallas `/admin/*`, e informa códigos y ausencia de errores de render; sin app disponible sale con exit distinto de 0 y mensaje claro.
  - [ ] [CA-2] `tests/test_ui_smoke_script.py` valida sintaxis, la lista de pantallas objetivo y la ausencia de dependencias nuevas, sin necesitar la app ni red.
  - [ ] [CA-3] El reporte entrega la evidencia de la revisión a 360/1280/1440: captura o checklist con los comandos ejecutados y las observaciones reales, indicando explícitamente si hubo o no navegador disponible, para que el coordinador la registre en `docs/resultados-pruebas-sprint003.md`.
- Pasos:
  - [ ] 1. Crear `scripts/ui-smoke.sh` con `set -euo pipefail`, comprobación de la URL base, login con credenciales de entorno (o cookie de sesión) y recorrido `GET` de las pantallas objetivo con códigos esperados.
  - [ ] 2. Crear `tests/test_ui_smoke_script.py` con las comprobaciones de CA-2.
  - [ ] 3. Levantar la app (Docker o `flask --app wsgi run` con PostgreSQL) y ejecutar `bash scripts/ui-smoke.sh`; revisar a 360/1280/1440 con navegador si está disponible o dejar el checklist de inspección con ancho, pantalla y resultado observado.
  - [ ] 4. Registrar en el reporte los comandos, los resultados y las observaciones para el documento de resultados del coordinador.
- Verificación: `bash scripts/ui-smoke.sh` → OK sin códigos inesperados; `python3 -m pytest tests/test_ui_smoke_script.py -q` → exit 0; checklist de 360/1280/1440 con evidencia honesta entregada al coordinador.

### [S003-T13] CI y cierre documental del Sprint 003
- Historia o requisito: A001-1, A001-5, DOD-8 del Sprint 003
- Cambio: añadir el workflow de integración continua `.github/workflows/ci.yml` que ejecute `python3 -m pytest -q` y, si es viable con servicio PostgreSQL, `bash scripts/test-postgres.sh` o un equivalente con servicio `postgres:16-alpine`; test que valide el YAML y su estructura sin requerir red; el coordinador actualiza arquitectura, README, resultados y `docs/sprints.md` y deja el estado de cierre documentado sin marcar DOD ni redactar postmortem.
- Archivos: crear `.github/workflows/ci.yml` · crear `tests/test_ci_workflow.py`
- Interfaces: Ninguna.
- Criterios de aceptación:
  - [ ] [CA-1] `.github/workflows/ci.yml` es YAML válido con disparadores `push` y `pull_request` y dos jobs o pasos diferenciados: suite SQLite (`python3 -m pytest -q`) y suite PostgreSQL (`bash scripts/test-postgres.sh` o servicio `postgres:16-alpine` con `TEST_DATABASE_URL`).
  - [ ] [CA-2] El workflow no contiene credenciales ni secretos en claro (solo valores de servicio de pruebas y `secrets.*` si aplica) y `tests/test_ci_workflow.py` valida su estructura sin requerir red ni dependencias nuevas.
  - [ ] [CA-3] `python3 -m pytest tests/test_ci_workflow.py -q` y la suite completa pasan, y `python3 .agent/sprint-planner/scripts/sprint.py revisar .` devuelve `OK: backlog coherente`.
- Pasos:
  - [ ] 1. Crear `.github/workflows/ci.yml` con job de suite SQLite y job de PostgreSQL (servicio o `scripts/test-postgres.sh`), versiones de Python alineadas con `pyproject.toml` (`>=3.12`) y sin secretos en claro.
  - [ ] 2. Crear `tests/test_ci_workflow.py` que lea el YAML y valide jobs, comandos, servicio de PostgreSQL y ausencia de credenciales fijas, sin dependencias nuevas.
  - [ ] 3. Ejecutar `python3 -m pytest tests/test_ci_workflow.py -q`, la suite completa y `python3 .agent/sprint-planner/scripts/sprint.py revisar .`.
  - [ ] 4. Entregar al coordinador la lista de documentos a actualizar (arquitectura, README, resultados, `docs/sprints.md`) sin marcar DOD ni crear postmortem.
- Verificación: `python3 -m pytest tests/test_ci_workflow.py -q` → exit 0; `python3 -m pytest -q` → exit 0; `python3 .agent/sprint-planner/scripts/sprint.py revisar .` → `OK: backlog coherente`.

---

## Plan de Ejecución Sugerido

| Fase | Tickets | Objetivo |
|---|---|---|
| Fase 1 (días 1-3) | S003-T1, S003-T2, S003-T3 | Base verificable: contrato de pruebas, arranque Docker en un comando y carga reproducible. |
| Fase 2 (días 3-6) | S003-T4, S003-T5, S003-T6 | Documentación reconciliada, CSRF en formularios web y backups/retención. |
| Fase 3 (días 6-12) | S003-T7, S003-T8, S003-T9, S003-T10 | Renovación del sistema visual, dashboard, artículos/movimientos y administración. |
| Fase 4 (días 12-15) | S003-T11, S003-T12, S003-T13 | Pruebas de interfaz/accesibilidad, revisión visual 360/1280/1440 y CI. |

---

## Riesgos y Mitigación

| # | Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|---|
| 1 | Renovar plantillas rompe aserciones previas de `tests/test_responsive.py` (`box-sizing`, `max-width`, `width: 100%`, media query) o de `tests/test_auth.py`. | Alta | Medio | T7 conserva esos atributos y exige ejecutar `tests/test_auth.py` y `tests/test_responsive.py`; T11 recién endurece el contrato visual. |
| 2 | Añadir CSRF a los formularios rompe los tests web y E2E existentes que envían `POST` sin token. | Alta | Medio | T5 modifica los tests web que envían formularios e incluye `tests/test_mvp_e2e.py` en su verificación; la API `/api/v1` queda exenta. |
| 3 | Los scripts de entorno, carga y backup dependen de Docker y en el entorno de agentes el daemon puede no estar disponible. | Media | Alto | T1/T2/T3/T6 exigen pruebas de sintaxis y tests unitarios sin Docker; la ejecución real se registra como evidencia explícita y honesta si no es posible. |
| 4 | `check_docs.py` sigue reportando observaciones porque los agentes no pueden editar `docs/`. | Alta | Medio | T4 separa el wrapper/tests del agente y la reconciliación del coordinador (`DEC-02`); el wrapper queda listo para que el coordinador lo cierre en verde. |
| 5 | La sesión de agente no tiene navegador, por lo que la revisión visual 360/1280/1440 no puede capturarse. | Media | Medio | T12 exige script de humo ejecutable y checklist honesto; la ausencia de captura no se disfraza de evidencia. |

---

## Resumen del Sprint

| Métrica | Valor |
|---|---|
| Total de Tickets | 13 |
| Total Story Points | 55 SP (capacidad 56 SP) |
| Grupos | 4 (S003-G1 a S003-G4) |
| Tickets con TDD: sí | 1 (S003-T5) |
| Tickets con verificación real opcional por Docker | 4 (S003-T1, S003-T2, S003-T3, S003-T6) |

---

## Definition of Done del sprint
- [ ] DOD-1: Las suites SQLite y PostgreSQL ejecutan `ESC-009` según la estrategia de `S003-T1` → `python3 -m pytest -q` → exit 0 sin skips no justificados (si quedan skips condicionados a PostgreSQL, están enumerados en `docs/arquitectura.md` y `docs/resultados-pruebas-sprint003.md`) y `bash scripts/test-postgres.sh` → exit 0 con `0 skipped`.
- [ ] DOD-2: El arranque Docker es reproducible en un comando sobre volumen vacío, con login API/web, `/health` y reinicio idempotente → `bash scripts/dev-up.sh --reset` → `/health` 200, `POST /api/v1/auth/login` 200, login web 200/302; segundo `bash scripts/dev-up.sh` → un único usuario admin en base.
- [ ] DOD-3: RNF-001 se mide con un comando sin exportar variables a mano → `bash scripts/run-load-test.sh` → exit 0 con `p95_ms < 500` para 50.000 artículos, 50 usuarios y 1.000 peticiones, y resultado anotado en `docs/resultados-carga-sprint002.md` o en el documento de resultados del Sprint 003.
- [ ] DOD-4: La documentación está reconciliada y `check_docs` en verde → `bash scripts/check-docs.sh` → `OK: estructura, citas y cobertura correctas` (exit 0), con `docs/arquitectura.md`, `README.md`, `docs/historias_usuario.md` (o supuesto canónico) y `docs/resultados-pruebas-sprint003.md` al día.
- [ ] DOD-5: Seguridad básica y CSRF → `python3 .agent/seguridad/scripts/seguridad.py controles . --red` → controles OK sin hallazgos abiertos; `python3 -m pytest tests/test_web_csrf.py -q` → exit 0; `git ls-files | grep -E '(^|/)\.env$'` → sin salida (ningún `.env` versionado).
- [ ] DOD-6: La interfaz renovada es accesible y responsiva en 360/1280/1440 → `python3 -m pytest tests/test_responsive.py tests/test_web_accessibility.py tests/test_web_visual_contract.py -q` → exit 0 y `bash scripts/ui-smoke.sh` → OK, con la revisión visual registrada en `docs/resultados-pruebas-sprint003.md`.
- [ ] DOD-7: Backups y retención de PostgreSQL probados y documentados → `bash -n scripts/backup-postgres.sh scripts/restore-postgres.sh` y `python3 -m pytest tests/test_backup_scripts.py -q` → exit 0, más una ejecución real de dump y restore contra PostgreSQL efímero con dump no vacío y restauración correcta.
- [ ] DOD-8: Integración continua válida y suite completa en verde → `python3 -m pytest tests/test_ci_workflow.py -q` y `python3 -m pytest -q` → exit 0 con `.github/workflows/ci.yml` incluyendo jobs de suite SQLite y PostgreSQL.
