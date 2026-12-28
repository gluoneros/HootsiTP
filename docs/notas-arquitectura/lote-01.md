# Notas de lectura — Lote 01

## Dockerfile
- **Responsabilidad:** Definir la imagen de contenedor para ejecutar la aplicación Flask `[verificado: Dockerfile:1-15]`.
- **Qué expone:** No declara `EXPOSE`; ejecuta `CMD python index.py` `[verificado: Dockerfile:15]`.
- **De qué depende:** Imagen base `alpine:3.20.2` (etapa descartada sin `AS` ni `COPY --from`), luego `python:3.8` y `requirements.txt` `[verificado: Dockerfile:1-13]`.
- **Datos que toca:** Copia todo el directorio actual a `/code` `[verificado: Dockerfile:9]`.
- **Requisitos relacionados:** `RNF-004`, `RNF-007`, `RF-013`.
- **Dudas:** No hay evidencia de por qué se mantuvo la etapa inicial `alpine:3.20.2` ni por qué usa `index.py` en lugar de `app.py` `[verificado: Dockerfile:1-15]`. Además `python:3.8` contradice `requires-python = ">=3.14"` de `pyproject.toml` `[verificado: pyproject.toml:4]`.

## app.py
- **Responsabilidad:** Punto de entrada principal del CRUD actual, instancia Flask, SQLAlchemy, modelo `Inventory` y rutas web/JSON `[verificado: app.py:1-99]`.
- **Qué expone:** Rutas `/additem` (`GET` JSON, `POST` form/redirect), `/` (`GET`), `/delete` (`GET`), `/delete/<int:item_id>` (`GET` borra y devuelve JSON), `/edit` (`GET`), `/edit/<int:item_id>` (`GET`/`POST` devuelve JSON en `POST`) `[verificado: app.py:24-95]`. Registra el blueprint `inventory` `[verificado: app.py:55]`.
- **De qué depende:** `flask`, `flask_sqlalchemy`, `routes.routes.*`, `models.inventorys.*`, `config.DATABASE_CONNECTION_URI` `[verificado: app.py:1-5]`.
- **Datos que toca:** Tabla `Inventory` (`id`, `name`, `price`, `mac_address`, `serial_number`, `manufacturer`, `description`) en MySQL vía `db.create_all()` al importar el módulo `[verificado: app.py:11-21,57-58]`.
- **Requisitos relacionados:** `RF-001`, `RF-003`, `RF-006`, `RF-008`, `RF-009`, `RF-012`, `RF-013`, `RNF-004`.
- **Dudas:** Duplica `db = SQLAlchemy(app)` e `Inventory` frente a `utils/db.py` y `models/inventorys.py` `[verificado: app.py:9-21]`. Arranca con `app.run(debug=True)` sin `host='0.0.0.0'` `[verificado: app.py:99]`.

## config.py
- **Responsabilidad:** Cargar variables de entorno desde `.env` y construir la URI de conexión a MySQL `[verificado: config.py:1-14]`.
- **Qué expone:** `DATABASE_CONNECTION_URI` (`mysql://{user}:{password}@{host}/{database}`) `[verificado: config.py:12]`.
- **De qué depende:** `python-dotenv`, `os.environ` (`MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_HOST`, `MYSQL_DATABASE`) `[verificado: config.py:1-10]`.
- **Datos que toca:** Variables de entorno de conexión a BD; no lee `MYSQL_PORT` (mencionado en `README.md`) `[verificado: config.py:7-12]`.
- **Requisitos relacionados:** `RF-013`, `RNF-004`.
- **Dudas:** Si falta cualquiera de las 4 variables, lanza `KeyError` al importar el módulo `[verificado: config.py:7-10]`.

## docker-compose.yml
- **Responsabilidad:** Orquestar los contenedores `flask_app` (`web`) y `flask_db` (`database`, imagen `mysql`) `[verificado: docker-compose.yml:1-20]`.
- **Qué expone:** Puertos `5000:5000` (app) y `3306:3306` (MySQL) `[verificado: docker-compose.yml:7-8,19-20]`.
- **De qué depende:** Build local `.` e imagen oficial `mysql` con `links` (directiva heredada) `[verificado: docker-compose.yml:6,11-15]`.
- **Datos que toca:** Define `MYSQL_ROOT_PASSWORD: root` (texto plano) y `MYSQL_DATABASE: contactsdb`, sin volumen persistente y sin pasar variables `MYSQL_*` a `flask_app` `[verificado: docker-compose.yml:4-20]`.
- **Requisitos relacionados:** `RF-013`, `RNF-004`, `RNF-007`.
- **Dudas:** Contradice `RF-013` y `RNF-007` (usa MySQL, sin volumen persistente y con contraseña hardcodeada).

## index.py
- **Responsabilidad:** Punto de entrada alternativo invocado por `Dockerfile` `[verificado: index.py:1-8]`, `[verificado: Dockerfile:15]`.
- **Qué expone:** Ejecuta `app.run(debug=True)` bajo `__main__` `[verificado: index.py:7-8]`.
- **De qué depende:** `app.app` y `utils.db.db` `[verificado: index.py:1-2]`.
- **Datos que toca:** Llama `db.create_all()` sobre `utils.db.db`, que no está inicializado con `init_app(app)` `[verificado: index.py:4-5]`, `[verificado: utils/db.py:3]`.
- **Requisitos relacionados:** `RNF-004`, `RNF-007`.
- **Dudas:** No hay evidencia de que funcione al ejecutarse; probablemente falla por contexto/instancia de `SQLAlchemy` sin enlazar `[inferido: de index.py:4-5 y utils/db.py:3]`.

## pyproject.toml
- **Responsabilidad:** Metadatos básicos del proyecto Python `[verificado: pyproject.toml:1-5]`.
- **Qué expone:** Nombre `hootsitp`, versión `0.1.0`, `requires-python = ">=3.14"`, `dependencies = []` `[verificado: pyproject.toml:1-5]`.
- **De qué depende:** Ninguna dependencia declarada `[verificado: pyproject.toml:5]`.
- **Datos que toca:** Ninguno.
- **Requisitos relacionados:** `RNF-007`.
- **Dudas:** Contradice `requirements.txt` (13 dependencias) y `Dockerfile` (`python:3.8`) `[verificado: pyproject.toml:4-5]`, `[verificado: requirements.txt:1-13]`, `[verificado: Dockerfile:7]`.

## requirements.txt
- **Responsabilidad:** Listar y fijar dependencias Python del proyecto `[verificado: requirements.txt:1-13]`.
- **Qué expone:** 13 paquetes fijados con `==`: `Flask==3.0.3`, `Flask-SQLAlchemy==3.1.1`, `SQLAlchemy==2.0.30`, `mysqlclient==2.2.4`, `python-dotenv==1.0.1`, entre otros `[verificado: requirements.txt:1-13]`.
- **De qué depende:** Índice PyPI y librerías del sistema para compilar `mysqlclient`.
- **Datos que toca:** Ninguno.
- **Requisitos relacionados:** `RF-013`, `RNF-003`, `RNF-007`.
- **Dudas:** Incluye `mysqlclient==2.2.4` y no incluye driver PostgreSQL (`psycopg`/`psycopg2`) ni librería de hashing (`bcrypt`/`argon2-cffi`).

## models/inventorys.py
- **Responsabilidad:** Definir el modelo SQLAlchemy `Inventory` usando `utils.db.db` `[verificado: models/inventorys.py:1-14]`.
- **Qué expone:** Clase `Inventory(db.Model)` con columnas `id`, `name`, `price`, `mac_address`, `serial_number`, `manufacturer`, `description` `[verificado: models/inventorys.py:4-11]`.
- **De qué depende:** `utils.db.db` `[verificado: models/inventorys.py:1]`.
- **Datos que toca:** Esquema de tabla `inventory` (misma definición duplicada en `app.py`) `[verificado: models/inventorys.py:4-11]`, `[verificado: app.py:11-21]`.
- **Requisitos relacionados:** `RF-003`, `RF-004`, `RF-008`, `RF-009`.
- **Dudas:** Se importa con `from models.inventorys import *` en `app.py` y `routes/routes.py`, pero `app.py` lo sobrescribe con su propia clase `Inventory` `[verificado: app.py:4,11]`, `[verificado: routes/routes.py:3]`.

## routes/routes.py
- **Responsabilidad:** Definir el blueprint `inventory` con la vista `/add` `[verificado: routes/routes.py:1-30]`.
- **Qué expone:** Ruta `GET /add` que renderiza `add.html` `[verificado: routes/routes.py:12-14]`. Contiene rutas comentadas para `/`, `/edit` y `/delete/<id>` `[verificado: routes/routes.py:7-10,16-30]`.
- **De qué depende:** `flask.Blueprint`, `render_template`, `models.inventorys.*` `[verificado: routes/routes.py:1-3]`.
- **Datos que toca:** Ninguno directamente en la ruta activa `/add` (solo renderiza plantilla).
- **Requisitos relacionados:** `RF-003`, `RF-012`.
- **Dudas:** No hay documentación de por qué se movieron las rutas de `routes/routes.py` a `app.py` dejándolas comentadas.

## utils/db.py
- **Responsabilidad:** Crear una instancia compartida de `SQLAlchemy()` sin enlazar a la app `[verificado: utils/db.py:1-3]`.
- **Qué expone:** Objeto `db = SQLAlchemy()` `[verificado: utils/db.py:3]`.
- **De qué depende:** `flask_sqlalchemy.SQLAlchemy` `[verificado: utils/db.py:1]`.
- **Datos que toca:** Ninguno por sí mismo (no se llama `db.init_app(app)` en ningún archivo del lote).
- **Requisitos relacionados:** `RF-013`.
- **Dudas:** Instancia huérfana frente a `db = SQLAlchemy(app)` en `app.py` `[verificado: app.py:9]`.
