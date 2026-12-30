## Hootsip inventory system! Flask

this project inventory system, CRUD application using flask and mysql using SQLAlchemy

### Installation with docker-compose

```
git clone https://github.com/gluoneros/HootsiTP
cd HootsiTP
docker-compose up
```

### Manual Installation

##### Requirements

* Python3
* Mysql

before run the app you must create the following environnment variables:

```
MYSQL_USER=
MYSQL_PASSWORD=
MYSQL_DATABASE=
MYSQL_HOST=
MYSQL_PORT=
```

```
git clone https://github.com/gluoneros/HootsiTP
cd HootsiTP
pip install -r requirements.txt
python app.py
```

### Pruebas

Ejecutar la suite completa en local (SQLite en memoria):

```
python3 -m pytest -q
```

Ejecutar la suite completa contra PostgreSQL 16 real (incluye el escenario de concurrencia `ESC-009` y no omite pruebas):

```
bash scripts/test-postgres.sh
```

El script levanta un contenedor PostgreSQL efímero, exporta `TEST_DATABASE_URL`, ejecuta `python3 -m pytest -q` y limpia el contenedor al terminar. Requiere Docker en ejecución.