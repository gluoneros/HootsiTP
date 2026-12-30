# Resultados de carga — Sprint 002 (S002-T13, RNF-001)

## Medición con índices (final)
- Fecha: 2026-12-30 04:35 UTC
- Comando: `python3 scripts/load_test_items.py --base-url http://127.0.0.1:5001 --items 50000 --users 50 --requests 1000 --max-p95-ms 500`
- Salida: `n=1000 p50_ms=42.9 p95_ms=90.1 max_ms=106.5 max_p95_ms=500.0 PASS` · exit 0
- Entorno: Docker Desktop 29.10.2, `postgres:16-alpine` en contenedor efímero (credenciales de prueba `test/test`, puerto aleatorio), app servida con `gunicorn -w 2 --threads 8 -b 127.0.0.1:5001 wsgi:app`, Python 3.14.4, Flask 3.1.3, SQLAlchemy 2.0.52, gunicorn 26.1.0, psycopg2.
- Datos sembrados (marcador `loadtest-`): 50.000 artículos activos, 50 usuarios activos, 5 categorías, 10 ubicaciones; verificado en base: `count(items WHERE name LIKE 'loadtest-%') = 50000`, `count(users WHERE email LIKE 'loadtest-%') = 50`.
- Esquema: migración inicial `afe3aaeb5bd9` + `0002_item_search` (B-tree compuesto `ix_items_active_id (active, id)`; GIN trigram con `pg_trgm` sobre `name`, `serial_number`, `manufacturer`).

## Medición base (sin índices de `0002_item_search`)
- Fecha: 2026-12-30 04:32 UTC
- Comando: idéntico, con la base migrada solo hasta `afe3aaeb5bd9`.
- Salida: `n=1000 p50_ms=51.8 p95_ms=78.2 max_ms=95.4 max_p95_ms=500.0 PASS` · exit 0
- Observación: con 50.000 artículos la consulta paginada ya cumple p95 < 500 ms sin los índices nuevos; se aplican igualmente por exigencia de CA-3 y porque aceleran el filtrado por `active` y la búsqueda de subcadena (`q`). Los índices GIN no cambian de forma medible esta consulta concreta (sin parámetro `q`), y no degradan la medición (78 → 90 ms dentro de la variación entre ejecuciones).

## Verificación independiente del coordinador (2026-12-30)
- Comando: `python3 scripts/load_test_items.py --base-url http://127.0.0.1:<puerto> --database-url postgresql+psycopg2://test:test@127.0.0.1:<puerto>/test --items 50000 --users 50 --requests 1000 --max-p95-ms 500`
- Salida: `n=1000 p50_ms=68.1 p95_ms=108.3 max_ms=128.8 max_p95_ms=500.0 PASS` · exit 0
- Entorno: PostgreSQL 16 (`postgres:16-alpine`) efímero en Docker, `flask --app wsgi db upgrade` (migraciones `afe3aaeb5bd9` + `0002_item_search`), app con `gunicorn -w 2 --threads 8`, Python 3.14.4.
- Comprobado en base: 50.000 artículos `loadtest-%`, 50 usuarios `loadtest-%` e índices `ix_items_active_id`, `ix_items_name_trgm`, `ix_items_serial_number_trgm`, `ix_items_manufacturer_trgm` presentes.

## Metodología
- Siembra SQLAlchemy por lotes (`INSERT` executemany, chunks de 2.000) dentro de la transacción de la sesión; reejecución idempotente: primero borra filas con el marcador `loadtest-`, luego inserta; si falla, rollback sin dejar estado inconsistente.
- Login real `POST /api/v1/auth/login` para los 50 usuarios (cookie de sesión por usuario).
- 1.000 peticiones `GET /api/v1/items?page=1&page_size=25` desde 50 hilos (`ThreadPoolExecutor`), conexión HTTP persistente por hilo.
- Percentiles por rango más cercano: posición `ceil(q/100 * n)` (1-based) de la lista ordenada.
- Exit 0 solo si `p95_ms < max_p95_ms`; exit 1 si lo supera; exit 2 ante error de configuración.
