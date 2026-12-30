# Threat model: HootsiTP
<!-- threat-model-format: 1 -->

*Borrador generado por el agente de seguridad a partir del código y `docs/spec.md`. Pendiente de revisión por los propietarios (dueños) del sistema.*

## System
HootsiTP es un monolito modular Flask + SQLAlchemy sobre PostgreSQL para inventario de mercancía (stock con entradas/salidas) y enseres (ciclo de vida activo/desgastado/de_baja). Se despliega con Docker Compose (gunicorn en `0.0.0.0:5000`), pensado para uso interno en red de la empresa. Expone vistas web por sesión de Flask y una API REST `/api/v1` con los mismos permisos. No envía: `tests/`, `docs/`, `.agent/`, scripts de prueba.

## Principals
- P1 Atacante anónimo: quien alcanza el puerto 5000 sin credenciales (red interna o expuesta por error). Controls: cualquier cuerpo/ruta/consulta HTTP. Trusted for: nada.
- P2 Operador autenticado (`operador`). Controls: formularios web y JSON de artículos, movimientos, categorías (lectura). Trusted for: registrar movimientos, crear/editar artículos dentro de su rol.
- P3 Administrador (`admin`). Controls: todo lo de P2 más categorías, campos dinámicos, ubicaciones y usuarios. Trusted for: configuración; no debe poder elevarse a sí mismo ni desactivar la última vía de administración sin darse cuenta.
- P4 Base de datos / entorno: PostgreSQL y variables de entorno (`DATABASE_URL`, `SECRET_KEY`). Trusted for: integridad del esquema; credenciales solo por entorno.

## Assets
- A1 Exactitud del stock y del historial de movimientos (sin stock negativo ni movimientos huérfanos).
- A2 Integridad del control de acceso (un operador no hace operaciones de admin; nadie opera sin sesión).
- A3 Credenciales de usuarios (hashes bcrypt nunca expuestos en respuestas ni logs).
- A4 `SECRET_KEY` de sesión (su fuga permite forjar sesiones).
- A5 Datos de inventario empresarial (confidencialidad interna).

## Wanted
- W1 Un usuario sin sesión accede a datos o mutaciones (API o web). Where: S1, S2. Why: RF-001 es Must.
- W2 Un `operador` ejecuta una operación reservada a `admin` (categorías, campos, usuarios, ubicaciones). Where: S1, S2. Why: RF-002 es Must.
- W3 El stock de mercancía queda incorrecto o negativo ante salidas concurrentes o cantidad inválida. Where: S3. Why: OBJ-1 y RNF-002 son Must.
- W4 Una contraseña o hash aparece en una respuesta API, log o mensaje de error. Where: S1. Why: RNF-003 es Must.
- W5 Un borrado físico destruye historial, o una mutación ocurre por GET. Where: S1, S2. Why: RF-009/RF-012.
- W6 Inyección o ejecución remota vía atributos dinámicos, plantillas o SQL. Where: S1, S2, S3. Why: atributos JSONB y consultas dinámicas.
- W7 Un secreto queda versionado en git o hardcodeado. Where: repo entero, compose. Why: alerta histórica ya abierta.

## Not wanted
- N1 Ausencia de CSRF en formularios web. Reason: fuera del alcance MVP según `docs/spec.md` y `docs/resultados-pruebas-sprint002.md` (deuda aceptada para endurecimiento posterior). Source: resultados-pruebas-sprint002.md "Limitaciones conocidas".
- N2 Cabeceras de endurecimiento HTTP (CSP, HSTS) ausentes en una app de red interna. Reason: mejora, no vulnerabilidad; se registra como endurecimiento si aplica. Source: `references/endurecimiento.md` del agente de seguridad.
- N3 DoS por volumen autenticado desde red interna confiable. Reason: RNF-001 acota a 50 usuarios concurrentes legítimos. Source: `docs/spec.md` RNF-001.
- N4 Defectos solo en código de tests, scripts auxiliares o docs. Reason: no se envían a producción. Source: estructura del repo.

## Validation
- V1 Un hallazgo nombra la petición concreta (método, ruta, cuerpo), el principal que la envía y la cadena archivo:línea hasta el efecto.
- V2 Verificación con la suite existente: `python3 -m pytest -q` (SQLite en memoria) y `bash scripts/test-postgres.sh` (PostgreSQL real, incluye ESC-009). Los comandos de comprobación por hallazgo van en `docs/seguridad.md`.

## Surfaces
### S1 API REST `/api/v1`
- paths: `hootsitp/api/**`, `hootsitp/errors.py`
- reached by: P1, P2, P3
- input: JSON de login, categorías, campos, ubicaciones, artículos, atributos dinámicos, movimientos, usuarios.
- invariants:
  - I1 Toda ruta `/api/v1` salvo `auth/login` exige sesión; sin ella responde 401. Enforced: `hootsitp/auth/decorators.py` `login_required`.
  - I2 Las rutas de administración exigen rol `admin`; otro rol recibe 403 sin mutación. Enforced: `hootsitp/auth/decorators.py` `roles_required`.
  - I3 Ninguna respuesta incluye `password_hash`. Enforced: `hootsitp/api/auth.py` (construcción de payload).
  - I4 Una salida de mercancía mayor al stock responde 409 y no crea movimiento. Enforced: `hootsitp/services/movements.py`.
- sinks: escrituras en PostgreSQL (sesión SQLAlchemy), consultas filtradas/paginadas, respuestas JSON.

### S2 Vistas web HTML
- paths: `hootsitp/web/**`, `templates/**`
- reached by: P1, P2, P3
- input: formularios (login, alta/edición de artículos, movimientos, administración), query strings de filtros.
- invariants:
  - I5 Sin sesión, toda vista protegida redirige a `/login`. Enforced: `hootsitp/auth/decorators.py` `_unauthorized`.
  - I6 Las pantallas de administración exigen `admin`. Enforced: `hootsitp/web/admin_*.py` decoradores.
  - I7 No existe ruta GET que mute o borre datos. Enforced: ausencia de tales rutas; probada por `tests/test_no_get_delete.py`.
- sinks: renderizado Jinja (autoescapado), redirecciones, mutaciones vía POST.

### S3 Servicios y capa de datos
- paths: `hootsitp/services/**`, `hootsitp/models/**`, `migrations/**`
- reached by: P2, P3 (vía S1/S2)
- input: cantidades, motivos, tipos de campo y valores de atributos ya validados por la capa API.
- invariants:
  - I8 Las escrituras de movimientos corren en transacción con bloqueo de fila; dos salidas concurrentes no dejan stock negativo. Enforced: `hootsitp/services/movements.py` (`SELECT ... FOR UPDATE`).
  - I9 Los valores de `attributes` JSONB se validan contra los campos activos de la categoría antes de persistir. Enforced: `hootsitp/services/attributes.py`.
- sinks: SQL (ORM SQLAlchemy parametrizado), JSONB, historial de movimientos.

### S4 Configuración y despliegue
- paths: `hootsitp/config.py`, `hootsitp/__init__.py`, `docker-compose.yml`, `Dockerfile`, `docker-entrypoint.sh`, `wsgi.py`, `.env.example`
- reached by: P4, operador de despliegue
- input: variables de entorno, archivos compose/Docker.
- invariants:
  - I10 Credenciales solo por variables de entorno; nada hardcodeado en compose ni en el código. Enforced: `hootsitp/config.py` `load_environment`, `docker-compose.yml` (`:?` obligatorias).
  - I11 En contenedor no corre `debug=True`; escucha en `0.0.0.0` vía gunicorn. Enforced: `Dockerfile` CMD, `hootsitp/config.py` FLASK_ENV.
- sinks: signing de sesión Flask, conexión a PostgreSQL, arranque de gunicorn.

## Global invariants
- G1 Ninguna ruta de mutación acepta GET. Enforced: pruebas `tests/test_no_get_delete.py`; decoradores de `hootsitp/api` y `hootsitp/web`.
- G2 Ningún error expuelve detalles internos ni secretos; formato uniforme `{"error": {code, message, details}}`. Enforced: `hootsitp/errors.py` `error_response` / `register_error_handlers`.
- G3 Todo dato de un usuario se filtra por `active` antes de usarse. Enforced: `hootsitp/auth/decorators.py` `get_current_user`.