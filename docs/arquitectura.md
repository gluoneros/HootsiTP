# Arquitectura: HootsiTP
Modo: existente · Estado: aprobado · Fecha: 2026-12-27

## Resumen
HootsiTP es actualmente un prototipo monolítico CRUD en Flask + SQLAlchemy + MySQL con un solo modelo (`Inventory`), rutas web y JSON mezcladas en `app.py`, una instancia duplicada de `SQLAlchemy`/`Inventory` sin enlazar y configuración Docker incoherente `[verificado: app.py:1-99]`, `[verificado: utils/db.py:1-3]`, `[verificado: docker-compose.yml:1-20]`.
Para cumplir [spec.md](file:///home/usuario/proyectos/HootsiTP/docs/spec.md), la arquitectura objetivo `[propuesto]` mantiene el monolito modular en Flask, unifica la capa de datos sobre PostgreSQL, agrega autenticación/roles (`admin`/`operador`), separa vistas HTML de `/api/v1/*`, e incorpora categorías, atributos dinámicos, ubicaciones, responsables y movimientos transaccionales.

## Componentes
| Componente | Responsabilidad | Ubicación | Depende de | Marca |
|---|---|---|---|---|
| Aplicación Flask / rutas actuales | Instancia `app`, modelo `Inventory`, vistas CRUD y JSON ad-hoc | `app.py` | `config.py`, `routes/routes.py`, `models/inventorys.py` | [verificado: app.py:1-99] |
| Blueprint `inventory` | Expone `GET /add` (otras rutas comentadas) | `routes/routes.py` | `models/inventorys.py` | [verificado: routes/routes.py:1-30] |
| Modelo duplicado | Define clase `Inventory` sobre `utils.db.db` | `models/inventorys.py` | `utils/db.py` | [verificado: models/inventorys.py:1-14] |
| Instancia DB huérfana | Declara `db = SQLAlchemy()` sin `init_app(app)` | `utils/db.py` | `flask_sqlalchemy` | [verificado: utils/db.py:1-3] |
| Configuración actual | Lee variables `MYSQL_*` de `.env` y arma URI MySQL | `config.py` | `python-dotenv`, `os.environ` | [verificado: config.py:1-14] |
| Arranque alternativo | Llama `db.create_all()` sobre `utils.db.db` y `app.run(debug=True)` | `index.py` | `app.py`, `utils/db.py` | [verificado: index.py:1-8] |
| Contenedores actuales | Orquesta `flask_app` y `flask_db` (`mysql`) | `Dockerfile`, `docker-compose.yml` | `requirements.txt`, `index.py` | [verificado: docker-compose.yml:1-20] |
| Capa de autenticación y RBAC | Sesiones/tokens, hash `bcrypt`/`Argon2`, roles `admin`/`operador` | `auth/` (futuro) | PostgreSQL | [propuesto] |
| Módulo de catálogo dinámico | Categorías (`mercancia`/`enser`), campos personalizados y baja lógica | `catalog/` (futuro) | PostgreSQL | [propuesto] |
| Módulo de movimientos e historial | Entradas/salidas de mercancía con bloqueo de fila y eventos de enseres | `movements/` (futuro) | PostgreSQL | [propuesto] |
| API REST `/api/v1` | Endpoints JSON con formato uniforme de errores | `api/` (futuro) | `auth/`, `catalog/`, `movements/` | [propuesto] |

## Diagrama
Estado actual (izquierda) y arquitectura objetivo (derecha):

```mermaid
flowchart LR
  subgraph Actual["Estado actual (verificado)"]
    U1[Usuario] --> APP["app.py (Flask + Inventory)"]
    APP --> BP["routes/routes.py (/add)"]
    APP --> MY[("MySQL (docker-compose)")]
    IDX["index.py"] -.-> UDB["utils/db.py (sin init_app)"]
    IDX --> APP
  end

  subgraph Objetivo["Estado objetivo (propuesto)"]
    U2["Usuario / Cliente API"] --> WEB["Vistas HTML / API /api/v1"]
    WEB --> AUTH["Auth y RBAC (admin/operador)"]
    AUTH --> SVC["Servicios (Catálogo y Movimientos)"]
    SVC --> PG[("PostgreSQL (JSONB + transacciones)")]
  end
```

## Flujos
Los flujos siguientes corresponden a los requisitos `Must` de [spec.md](file:///home/usuario/proyectos/HootsiTP/docs/spec.md):

1. **Autenticación y permisos (`RF-001`, `RF-002`)** `[propuesto]`:
   - El cliente envía credenciales a `/login` o `POST /api/v1/auth/login`.
   - `auth/` valida hash (`bcrypt`/`Argon2`) contra PostgreSQL y emite sesión/token con rol (`admin`/`operador`).
   - Si no hay sesión válida: API responde `401`; web redirige a `/login`. Si el rol no alcanza: API responde `403`.
2. **Categorías y atributos dinámicos (`RF-003`, `RF-004`, `RF-005`)** `[propuesto]`:
   - `admin` crea/edita categoría (`mercancia`/`enser`) y campos tipados (`text`, `number`, `date`, `boolean`, `select`).
   - Al crear/editar un artículo, `catalog/` valida los campos base y los atributos activos de su categoría; si falta un campo requerido o el tipo es inválido, responde `400`.
   - Al desactivar un campo (`active=false`), se oculta en formularios nuevos sin modificar valores previos almacenados en artículos existentes.
3. **Movimientos de mercancía (`RF-006`, `RF-007`, `RNF-002`)** `[propuesto]`:
   - `operador` o `admin` envía `{type: "in"|"out", quantity, reason, location_id}` a `/items/{id}/movements` o `POST /api/v1/items/{id}/movements`.
   - `movements/` abre una transacción en PostgreSQL con bloqueo de fila (`SELECT ... FOR UPDATE`) sobre el artículo.
   - Si `type == "out"` y `quantity > stock_actual`, hace rollback y responde `409` sin crear movimiento ni alterar saldo.
4. **Ciclo de vida de enseres y baja lógica (`RF-008`, `RF-009`, `RF-012`)** `[propuesto]`:
   - `operador` o `admin` registra cambio de estado (`activo`/`desgastado`/`de_baja`), ubicación y responsable mediante `POST`/`PATCH`.
   - Cada cambio persiste en historial con usuario, fecha y motivo. Inactivar marca `active=false` sin borrado físico.
   - *Nota actual:* hoy el borrado físico ocurre en `GET /delete/<int:item_id>` `[verificado: app.py:70-75]` y debe eliminarse.

## Datos
- **Actual `[verificado: app.py:11-21]`:** Única tabla `Inventory` en MySQL con `id`, `name`, `price`, `mac_address`, `serial_number`, `manufacturer`, `description`. Sin usuarios, ubicaciones, categorías ni historial. La base en Compose se llama `contactsdb` `[verificado: docker-compose.yml:18]`.
- **Objetivo `[propuesto]`:** PostgreSQL como única BD con volumen persistente en Docker:
  - `users` (`id`, `name`, `email`, `password_hash`, `role`, `active`).
  - `locations` (`id`, `name`, `area`, `description`, `active`).
  - `categories` (`id`, `name`, `kind` [`mercancia`|`enser`], `active`).
  - `category_fields` (`id`, `category_id`, `key`, `label`, `type`, `required`, `options`, `active`).
  - `items` (`id`, `category_id`, `location_id`, `responsible_id`, `name`, `price`, `serial_number`, `manufacturer`, `description`, `attributes` JSONB, `stock` int para mercancía, `status` para enser, `active`).
  - `movements` (`id`, `item_id`, `user_id`, `location_id`, `responsible_id`, `type`/`event`, `quantity`, `status`, `reason`, `created_at`).
- **Sensibilidad:** Datos internos de inventario empresarial; credenciales de acceso (`password_hash`) tratadas como dato sensible (nunca expuestas en API ni logs) y sin datos personales sensibles ni pagos según `docs/spec.md`.

## Interfaces
- **Actuales `[verificado: app.py:24-95]`, `[verificado: routes/routes.py:12-14]`:**
  - `GET /`, `GET /add`, `GET/POST /additem`, `GET /delete`, `GET /delete/<int:item_id>`, `GET /edit`, `GET/POST /edit/<int:item_id>`.
- **Objetivo:** Pantallas web y API REST `/api/v1/*` definidas en la sección 4 de [spec.md](file:///home/usuario/proyectos/HootsiTP/docs/spec.md#L56-L86).

## Límites de confianza
- **Entradas no confiables:** Parámetros de query, cuerpos JSON de `/api/v1/*`, formularios HTML (incluidos `attributes` dinámicos y `quantity`) y credenciales de inicio de sesión.
- **Validación actual:** No existe validación de tipos ni esquemas; `app.py` lee `request.form[...]` directamente `[verificado: app.py:27-35]`, `[verificado: app.py:85-92]`.
- **Validación objetivo `[propuesto]`:** Validar esquema, tipos y permisos en cada endpoint/servicio antes de escribir en PostgreSQL; errores `400/401/403/404/409` en formato uniforme.
- **Secretos:** `config.py` lee variables desde `.env` / entorno `[verificado: config.py:5-10]`; actualmente `docker-compose.yml` hardcodea `MYSQL_ROOT_PASSWORD: root` `[verificado: docker-compose.yml:17]`. Según `docs/diagnostico-scout.md`, existe además un alerta histórica de `.env` con `SECRET_KEY` en commits antiguos (`64444bb`/`53cb778`) pendiente de confirmar.

## Decisiones
### ADR-001: Migrar de MySQL a PostgreSQL (aceptada)
- **Contexto:** `RF-013` en `docs/spec.md` establece PostgreSQL en sustitución de MySQL; el código actual aún usa `mysqlclient` e imagen `mysql` `[verificado: requirements.txt:9]`, `[verificado: docker-compose.yml:15]`.
- **Decisión:** Usar PostgreSQL como base de datos única del sistema.
- **Alternativas:** Mantener MySQL (descartada por decisión del usuario en ideación).
- **Consecuencias:** Permite `JSONB` para atributos dinámicos y bloqueo de fila robusto para `RNF-002`, pero obliga a reemplazar driver, URI, `docker-compose.yml` y migraciones de esquema.

### ADR-002: Exponer interfaz web HTML + API REST `/api/v1` desde el MVP (aceptada)
- **Contexto:** El código actual mezcla vistas HTML con respuestas JSON ad-hoc en `app.py` `[verificado: app.py:24-53]`, `[verificado: app.py:70-75]`, `[verificado: app.py:82-95]`.
- **Decisión:** Separar vistas HTML de una API REST `/api/v1` con formato uniforme de errores y mismas reglas de negocio desde el MVP (decisión del usuario en ideación).
- **Alternativas:** Solo interfaz HTML en el MVP (descartada por el usuario).
- **Consecuencias:** Facilita futuras integraciones, pero aumenta el esfuerzo de implementación y pruebas iniciales.

### ADR-003: Unificar `db` y modelos en una sola instancia antes de agregar features (propuesta)
- **Contexto:** `app.py` duplica `db` e `Inventory` frente a `utils/db.py` y `models/inventorys.py`, e `index.py` llama `db.create_all()` sobre la instancia no ligada `[verificado: app.py:9-21]`, `[verificado: index.py:4-5]`, `[verificado: utils/db.py:3]`.
- **Decisión:** Adoptar patrón factory de Flask (`create_app`) o instancia única `db = SQLAlchemy()` inicializada con `db.init_app(app)` y eliminar el modelo duplicado.
- **Alternativas:** Mantener todo en un solo archivo `app.py` (descartada porque dificulta probar y escalar auth, catálogo y movimientos).
- **Consecuencias:** Habilita pruebas unitarias/integración limpias y un único punto de entrada.

### ADR-004: Almacenar atributos dinámicos con `category_fields` + valores `JSONB` (propuesta)
- **Contexto:** `RF-004` y `RF-005` requieren agregar, editar y desactivar campos por categoría sin alterar el esquema SQL ni perder valores históricos.
- **Decisión:** Tabla `category_fields` para el esquema lógico por categoría y columna `JSONB` (`attributes`) en `items` para los valores guardados.
- **Alternativas:** Modelo EAV (Entity-Attribute-Value) con una tabla de filas por atributo (más joins a 50.000 artículos); columnas dinámicas vía `ALTER TABLE` (riesgoso en producción).
- **Consecuencias:** Consultas más simples e indexables con GIN en PostgreSQL; requiere validación estricta en la capa de aplicación antes de persistir.

## Dudas
- ¿Por qué existen dos Dockerfiles (`Dockerfile` y `hootsip.dockerfile`) y una etapa `alpine:3.20.2` descartada en `Dockerfile`? *(No verificado en el código; preguntar al responsable del repo).*
- ¿Por qué `pyproject.toml` declara `requires-python = ">=3.14"` y `dependencies = []` mientras `Dockerfile` usa `python:3.8` y `requirements.txt` fija 13 paquetes? *(Preguntar al responsable qué versión de Python es la objetivo).*
- ¿Cuál será el método de autenticación definitivo para `/api/v1` (cookie de sesión compartida con web vs. JWT/token)? *(Abierta en `docs/spec.md` §10).*
- ¿El `SECRET_KEY` del `.env` histórico señalado en `docs/diagnostico-scout.md` (commits `64444bb`/`53cb778`) correspondía a un entorno real? *(Abierta en `docs/spec.md` §10).*
- ¿Qué estrategia de backups/retención de PostgreSQL requiere la empresa? *(Abierta en `docs/spec.md` §10).*
