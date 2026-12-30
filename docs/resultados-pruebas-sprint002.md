# Resultados de pruebas — Sprint 002

## Resumen
- Fecha: 2026-12-30.
- `python3 -m pytest -q`: **297 passed, 2 skipped** en SQLite; los dos skips son los casos condicionados a PostgreSQL en el entorno local.
- `bash scripts/test-postgres.sh`: **297 passed**, exit 0, sin skips, en PostgreSQL 16 efímero (`postgres:16-alpine`) mediante Docker. ESC-009 quedó ejecutado dentro de la suite PostgreSQL.
- `python3 -m pytest tests/test_mvp_e2e.py tests/test_responsive.py -q`: **5 passed**, exit 0.
- `python3 .agent/sprint-planner/scripts/sprint.py revisar .`: `OK: backlog coherente`.

## Cobertura de escenarios
- **ESC-001:** API sin sesión devuelve 401 y web protegida redirige a login.
- **ESC-002:** operador recibe 403 en API y administración web, sin mutación.
- **ESC-003:** categoría `Laptops`, campo `ram_gb` requerido numérico; rechazo y aceptación en API y web.
- **ESC-004:** campo desactivado desaparece del alta y conserva valor histórico en API/detalle.
- **ESC-005/006:** entradas/salidas actualizan stock; salida excesiva devuelve 409 sin movimiento.
- **ESC-007:** estado y reasignación de enser con ubicación/responsable e historial.
- **ESC-008:** baja lógica oculta por defecto y conserva detalle/historial.
- **ESC-009:** concurrencia de salidas y bloqueo de fila ejecutados con PostgreSQL real por `scripts/test-postgres.sh`.
- **ESC-010:** rutas GET de borrado inexistentes/no permitidas no mutan datos.
- **ESC-011:** compose, entrypoint, migraciones, PostgreSQL y ausencia de `.env` versionado verificados por tests.

## Responsividad
- `tests/test_responsive.py`: **3 passed**. Verifica `viewport`, herencia de `base.html`, `box-sizing: border-box`, anchos fluidos, `max-width` y media query móvil en login, dashboard, alta/detalle de artículo, movimientos y administración.
- Verificación manual de las pantallas `/login`, `/`, `/items/new`, `/items/1/movements`, `/admin/categories`, `/admin/locations` y `/admin/users` a 360px y 1280px: **pendiente de navegador visual en este entorno**. La suite estática no sustituye esa comprobación; no se declara ausencia visual de overflow sin esa revisión.

## Limitaciones conocidas
- No se ejecutó una captura visual con navegador por indisponibilidad del host/binario de navegador en el entorno de agentes.
- Los `skips` de la suite SQLite corresponden a pruebas que requieren PostgreSQL; la ejecución PostgreSQL real no tuvo skips.
- Los formularios web no incorporan CSRF en este sprint; no está en la especificación MVP y queda como endurecimiento posterior.
