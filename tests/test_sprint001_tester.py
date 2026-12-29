"""Suite de pruebas del probador (independiente) para Sprint 001.

Cubre los criterios de aceptación S001-T1..T9 contra la interfaz real
(API REST + archivos de configuración). No confía en la evidencia del
desarrollador: se re-deriva todo de docs/spec.md y docs/backlog-sprint001.md.
"""

import os
import re
import threading
from pathlib import Path

import pytest
from flask import abort, current_app, jsonify

from hootsitp import create_app, db
from hootsitp.auth.decorators import login_required, roles_required
from hootsitp.auth.security import hash_password
from hootsitp.models import Category, Item, Location, Movement, User

ROOT = Path(__file__).resolve().parent.parent

PASSWORD = "correct horse battery staple"


# ---------------------------------------------------------------- helpers
def _add_user(db_session, *, email="person@example.com", role="operador",
              active=True, name="Example Person"):
    current_app.config["BCRYPT_LOG_ROUNDS"] = 4
    user = User(name=name, email=email,
                password_hash=hash_password(PASSWORD), role=role, active=active)
    db_session.add(user)
    db_session.commit()
    return user


def _login(client, *, email="person@example.com", password=PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def _make_category(db_session, *, name="Categoria", kind="mercancia", active=True):
    cat = Category(name=name, kind=kind, active=active)
    db_session.add(cat)
    db_session.commit()
    return cat


def _make_location(db_session, *, name="Ubicacion", area=None, description=None, active=True):
    loc = Location(name=name, area=area, description=description, active=active)
    db_session.add(loc)
    db_session.commit()
    return loc


def _make_item(db_session, *, category, name="Articulo", price=0, location=None,
               responsible=None, attributes=None, serial_number=None,
               manufacturer=None, active=True):
    item = Item(
        name=name,
        category_id=category.id,
        price=price,
        location_id=location.id if location else None,
        responsible_id=responsible.id if responsible else None,
        attributes=attributes or {},
        serial_number=serial_number,
        manufacturer=manufacturer,
        active=active,
    )
    db_session.add(item)
    db_session.commit()
    return item


# ================================================================ S001-T1
def test_t1_ca1_factory_health_and_single_db(client, app):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
    assert app.extensions["sqlalchemy"] is db


def test_t1_ca1_factory_reads_env_and_override(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///from-env.db")
    monkeypatch.setenv("SECRET_KEY", "environment-key")
    env_app = create_app({"TESTING": True})
    assert env_app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///from-env.db"
    assert env_app.secret_key == "environment-key"

    overridden = create_app({"TESTING": True, "DATABASE_URL": "sqlite://", "SECRET_KEY": "override"})
    assert overridden.config["SQLALCHEMY_DATABASE_URI"] == "sqlite://"
    assert overridden.secret_key == "override"


def test_t1_ca2_item_model_base_fields_no_mac():
    from sqlalchemy.dialects.postgresql import JSONB

    columns = Item.__table__.columns
    for field in ("name", "price", "serial_number", "manufacturer", "description"):
        assert field in columns
    assert "mac_address" not in columns
    assert isinstance(columns["attributes"].type._variant_mapping["postgresql"], JSONB)
    assert columns["stock"].default.arg == 0
    assert columns["status"].nullable is True
    assert columns["active"].default.arg is True


@pytest.mark.parametrize(
    "status,code",
    [(400, "bad_request"), (401, "unauthorized"), (403, "forbidden"),
     (404, "not_found"), (409, "conflict")],
)
def test_t1_ca3_api_errors_uniform_json(app, client, status, code):
    @app.get(f"/api/test-error/{status}")
    def failing_route():
        abort(status, description="boom")

    response = client.get(f"/api/test-error/{status}")
    assert response.status_code == status
    assert response.get_json() == {"error": {"code": code, "message": "boom", "details": {}}}
    assert response.mimetype == "application/json"


def test_t1_ca4_no_mysql_or_hardcoded_secrets_in_package():
    package = ROOT / "hootsitp"
    offenders = []
    secret_re = re.compile(r'SECRET_KEY\s*=\s*["\'][^"\']+["\']')
    password_re = re.compile(r'(?:password|passwd)\s*=\s*["\'][^"\']+["\']')
    for path in package.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if re.search(r"mysql", text, re.IGNORECASE):
            offenders.append((str(path), "mysql"))
        if secret_re.search(text):
            offenders.append((str(path), "hardcoded SECRET_KEY"))
        if password_re.search(text):
            offenders.append((str(path), "hardcoded password"))
    assert not offenders, offenders


def test_t1_ca5_missing_database_url_raises(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("TESTING", raising=False)
    with pytest.raises((RuntimeError, ValueError), match="DATABASE_URL"):
        create_app()


# ================================================================ S001-T2
def test_t2_ca1_docker_compose_postgres_volume_env():
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "postgres:16-alpine" in text
    assert re.search(r"^volumes:\s*\n\s+pgdata:", text, re.MULTILINE)
    assert "pgdata:/var/lib/postgresql/data" in text
    assert "${DATABASE_URL" in text
    assert "${SECRET_KEY" in text
    for forbidden in ("mysql", "contactsdb", "MYSQL_ROOT_PASSWORD", "links:"):
        assert forbidden not in text


def test_t2_ca2_dockerfile_single_stage_gunicorn():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert text.count("FROM ") == 1
    assert "python:3.12-slim" in text
    assert "requirements.txt" in text
    assert "gunicorn" in text
    assert "0.0.0.0:5000" in text
    assert "wsgi:app" in text
    assert "debug=True" not in text
    for forbidden in ("alpine:3.20.2", "python:3.8"):
        assert forbidden not in text


def test_t2_ca3_requirements_dependencies():
    text = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "mysqlclient" not in text
    for dep in ("Flask", "Flask-SQLAlchemy", "SQLAlchemy", "psycopg2-binary",
                "bcrypt", "python-dotenv", "gunicorn", "pytest"):
        assert dep in text


def test_t2_ca4_env_example_and_wsgi():
    env = (ROOT / ".env.example").read_text(encoding="utf-8")
    for var in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB",
                "DATABASE_URL", "SECRET_KEY", "BCRYPT_LOG_ROUNDS"):
        assert var + "=" in env
    assert "replace_with" in env  # placeholders, sin secretos reales
    wsgi = (ROOT / "wsgi.py").read_text(encoding="utf-8")
    assert re.search(r"app\s*=\s*create_app\(\)", wsgi)


# ================================================================ S001-T3
def test_t3_ca1_no_get_delete_routes(client, db_session):
    cat = _make_category(db_session)
    item = _make_item(db_session, category=cat)
    item_id = item.id
    assert client.get("/delete/1").status_code in (404, 405)
    assert client.get(f"/delete/{item_id}").status_code in (404, 405)
    assert client.get(f"/api/v1/items/{item_id}/delete").status_code in (404, 405)
    # el artículo sigue intacto
    assert db_session.get(Item, item_id) is not None


def test_t3_ca2_legacy_reexports_single_db_and_no_inventory():
    import models.inventorys as legacy_models
    import utils.db as legacy_db
    from hootsitp.extensions import db as canonical_db

    assert legacy_db.db is canonical_db
    assert not hasattr(legacy_models, "Inventory")
    assert legacy_models.Item is Item


def test_t3_ca3_app_and_index_thin_wrappers():
    for filename in ("app.py", "index.py"):
        text = (ROOT / filename).read_text(encoding="utf-8")
        assert "create_app" in text
        assert "db.create_all" not in text
        assert "SQLAlchemy()" not in text
        assert "0.0.0.0" in text
        assert "debug=False" in text


def test_t3_ca4_routes_no_physical_delete():
    text = (ROOT / "routes" / "routes.py").read_text(encoding="utf-8")
    assert "delete" not in text.lower()
    assert "/delete" not in text


# ================================================================ S001-T4
def test_t4_ca1_login_valid_invalid_inactive_no_hash(client, db_session):
    active = _add_user(db_session)
    inactive = _add_user(db_session, email="inactive@example.com", active=False)

    for payload in (
        {"email": active.email, "password": "wrong"},
        {"email": "missing@example.com", "password": PASSWORD},
        {"email": inactive.email, "password": PASSWORD},
        {},
        [],
    ):
        response = client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 401
        assert response.get_json()["error"]["code"] == "invalid_credentials"
        assert "password_hash" not in response.get_data(as_text=True)

    response = client.post("/api/v1/auth/login",
                           json={"email": active.email, "password": PASSWORD})
    assert response.status_code == 200
    assert response.get_json() == {"id": active.id, "name": active.name,
                                   "email": active.email, "role": active.role}
    assert "password_hash" not in response.get_data(as_text=True)


def test_t4_ca2_logout_requires_session_and_clears(client, db_session):
    user = _add_user(db_session)
    assert client.post("/api/v1/auth/logout").status_code == 401
    _login(client, email=user.email)
    response = client.post("/api/v1/auth/logout")
    assert response.status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 401


def test_t4_ca3_web_redirect_api_401_403(app, client, db_session):
    @app.get("/api/protected")
    @login_required
    def api_protected():
        return jsonify({"ok": True})

    @app.get("/api/admin-only")
    @roles_required("admin")
    def admin_only():
        return jsonify({"ok": True})

    @app.get("/protected")
    @login_required
    def web_protected():
        return "ok"

    assert client.get("/protected").status_code == 302
    assert client.get("/protected").headers["Location"].endswith("/login")
    assert client.get("/api/protected").status_code == 401
    assert client.get("/api/admin-only").status_code == 401

    user = _add_user(db_session)  # rol operador
    _login(client, email=user.email)
    assert client.get("/api/protected").status_code == 200
    response = client.get("/api/admin-only")
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "forbidden"


def test_t4_ca4_blueprint_auto_registers_modules(app):
    rules = {rule.rule for rule in app.url_map.iter_rules()}
    for path in (
        "/api/v1/auth/login",
        "/api/v1/auth/logout",
        "/api/v1/users",
        "/api/v1/locations",
        "/api/v1/categories",
        "/api/v1/items",
        "/api/v1/items/<int:item_id>",
        "/api/v1/items/<int:item_id>/movements",
    ):
        assert path in rules, path


def test_t4_ca5_login_form_and_error_message(client, db_session):
    user = _add_user(db_session)
    page = client.get("/login")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert 'name="email"' in html
    assert 'name="password"' in html
    assert 'type="password"' in html

    bad = client.post("/login", data={"email": user.email, "password": "bad"})
    assert bad.status_code == 200
    assert "inválidos" in bad.get_data(as_text=True)

    # proxy estático del no-desborde a 360px: viewport + ancho fluido
    assert 'name="viewport"' in html
    assert "max-width" in html
    assert "width: 100%" in html


# ================================================================ S001-T5
def test_t5_ca1_users_401_403_no_mutation(client, db_session):
    assert client.get("/api/v1/users").status_code == 401
    assert client.post("/api/v1/users", json={
        "name": "X", "email": "x@x.com", "password": "12345678", "role": "operador"
    }).status_code == 401
    assert client.patch("/api/v1/users/1", json={"name": "X"}).status_code == 401

    op = _add_user(db_session, email="op@example.com", role="operador")
    _login(client, email=op.email)
    assert client.get("/api/v1/users").status_code == 403
    assert client.post("/api/v1/users", json={
        "name": "X", "email": "y@x.com", "password": "12345678", "role": "operador"
    }).status_code == 403
    assert client.patch("/api/v1/users/1", json={"name": "Z"}).status_code == 403

    assert db_session.query(User).count() == 1  # solo el operador existente


def test_t5_ca2_create_user_validation_409(client, db_session):
    admin = _add_user(db_session, role="admin")
    _login(client, email=admin.email)

    response = client.post("/api/v1/users", json={
        "name": "New", "email": "new@example.com", "password": "12345678",
        "role": "operador"})
    assert response.status_code == 201
    body = response.get_json()
    assert body["email"] == "new@example.com"
    assert body["role"] == "operador"
    assert "password_hash" not in body
    stored = db_session.query(User).filter_by(email="new@example.com").first()
    assert stored.password_hash.startswith("$2")

    # contraseña corta
    assert client.post("/api/v1/users", json={
        "name": "A", "email": "a@x.com", "password": "short", "role": "operador"
    }).status_code == 400
    # falta name
    assert client.post("/api/v1/users", json={
        "email": "b@x.com", "password": "12345678", "role": "operador"
    }).status_code == 400
    # rol inválido
    assert client.post("/api/v1/users", json={
        "name": "B", "email": "c@x.com", "password": "12345678", "role": "super"
    }).status_code == 400
    # email duplicado -> 409
    assert client.post("/api/v1/users", json={
        "name": "Dup", "email": "new@example.com", "password": "12345678",
        "role": "operador"}).status_code == 409


def test_t5_ca3_list_users_no_hash(client, db_session):
    admin = _add_user(db_session, role="admin")
    _add_user(db_session, email="other@example.com", role="operador")
    _login(client, email=admin.email)
    response = client.get("/api/v1/users")
    assert response.status_code == 200
    body = response.get_json()
    assert isinstance(body, list) and len(body) == 2
    for user in body:
        assert "password_hash" not in user
        assert set(user) == {"id", "name", "email", "role", "active"}


def test_t5_ca4_patch_user(client, db_session):
    admin = _add_user(db_session, role="admin")
    target = _add_user(db_session, email="target@example.com", role="operador")
    _login(client, email=admin.email)

    response = client.patch(f"/api/v1/users/{target.id}",
                            json={"name": "Renamed", "role": "admin", "active": False})
    assert response.status_code == 200
    body = response.get_json()
    assert body["name"] == "Renamed"
    assert body["role"] == "admin"
    assert body["active"] is False

    assert client.patch("/api/v1/users/9999", json={"name": "X"}).status_code == 404
    assert client.patch(f"/api/v1/users/{target.id}", json={"role": "boss"}).status_code == 400
    assert client.patch(f"/api/v1/users/{target.id}", json={"active": "yes"}).status_code == 400
    assert client.patch(f"/api/v1/users/{target.id}", json={}).status_code == 400


# ================================================================ S001-T6
def test_t6_ca1_list_locations_roles_filter(client, db_session):
    active = _make_location(db_session, name="Bodega")
    inactive = _make_location(db_session, name="Taller", active=False)

    assert client.get("/api/v1/locations").status_code == 401

    admin = _add_user(db_session, role="admin")
    _login(client, email=admin.email)
    response = client.get("/api/v1/locations")
    assert response.status_code == 200
    names = [loc["name"] for loc in response.get_json()]
    assert "Bodega" in names and "Taller" not in names

    response = client.get("/api/v1/locations?active=false")
    assert [loc["name"] for loc in response.get_json()] == ["Taller"]

    op = _add_user(db_session, email="op@example.com", role="operador")
    _login(client, email=op.email)
    assert client.get("/api/v1/locations").status_code == 200


def test_t6_ca2_create_location(client, db_session):
    admin = _add_user(db_session, role="admin")
    op = _add_user(db_session, email="op@example.com", role="operador")

    _login(client, email=op.email)
    assert client.post("/api/v1/locations", json={"name": "X"}).status_code == 403

    _login(client, email=admin.email)
    response = client.post("/api/v1/locations",
                           json={"name": "Bodega", "area": "A1", "description": "d"})
    assert response.status_code == 201
    assert response.get_json()["name"] == "Bodega"
    assert response.get_json()["active"] is True

    assert client.post("/api/v1/locations", json={"area": "A"}).status_code == 400
    assert client.post("/api/v1/locations", json={"name": ""}).status_code == 400
    assert client.post("/api/v1/locations", json={"name": "Bodega"}).status_code == 409


def test_t6_ca3_patch_location(client, db_session):
    admin = _add_user(db_session, role="admin")
    loc1 = _make_location(db_session, name="Bodega")
    loc2 = _make_location(db_session, name="Taller")
    _login(client, email=admin.email)

    response = client.patch(f"/api/v1/locations/{loc1.id}",
                            json={"name": "Bodega Central", "area": "A2",
                                  "description": "desc", "active": False})
    assert response.status_code == 200
    assert response.get_json()["name"] == "Bodega Central"
    assert response.get_json()["active"] is False

    assert client.patch("/api/v1/locations/9999", json={"name": "X"}).status_code == 404
    assert client.patch(f"/api/v1/locations/{loc2.id}",
                        json={"name": "Bodega Central"}).status_code == 409


# ================================================================ S001-T7
def test_t7_ca1_list_categories_filter_fields(client, db_session):
    merc = _make_category(db_session, name="Merc", kind="mercancia")
    _make_category(db_session, name="Enser", kind="enser", active=False)

    assert client.get("/api/v1/categories").status_code == 401

    admin = _add_user(db_session, role="admin")
    _login(client, email=admin.email)
    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    body = response.get_json()
    names = [cat["name"] for cat in body]
    assert "Merc" in names and "Enser" not in names
    for cat in body:
        assert "fields" in cat and cat["fields"] == []

    response = client.get("/api/v1/categories?kind=mercancia")
    assert all(cat["kind"] == "mercancia" for cat in response.get_json())

    response = client.get("/api/v1/categories?active=false")
    assert [cat["name"] for cat in response.get_json()] == ["Enser"]

    op = _add_user(db_session, email="op@example.com", role="operador")
    _login(client, email=op.email)
    assert client.get("/api/v1/categories").status_code == 200


def test_t7_ca2_create_category(client, db_session):
    admin = _add_user(db_session, role="admin")
    op = _add_user(db_session, email="op@example.com", role="operador")

    _login(client, email=op.email)
    assert client.post("/api/v1/categories",
                       json={"name": "X", "kind": "mercancia"}).status_code == 403

    _login(client, email=admin.email)
    response = client.post("/api/v1/categories", json={"name": "Laptops", "kind": "enser"})
    assert response.status_code == 201
    assert response.get_json()["kind"] == "enser"
    assert response.get_json()["fields"] == []

    assert client.post("/api/v1/categories",
                       json={"name": "Y", "kind": "other"}).status_code == 400
    assert client.post("/api/v1/categories",
                       json={"name": "", "kind": "mercancia"}).status_code == 400
    assert client.post("/api/v1/categories",
                       json={"name": "Laptops", "kind": "enser"}).status_code == 409


def test_t7_ca3_patch_category(client, db_session):
    admin = _add_user(db_session, role="admin")
    cat1 = _make_category(db_session, name="Cat1", kind="mercancia")
    cat2 = _make_category(db_session, name="Cat2", kind="enser")
    _login(client, email=admin.email)

    response = client.patch(f"/api/v1/categories/{cat1.id}",
                            json={"name": "Cat1 Renamed", "active": False})
    assert response.status_code == 200
    assert response.get_json()["name"] == "Cat1 Renamed"
    assert response.get_json()["active"] is False

    assert client.patch("/api/v1/categories/9999", json={"name": "X"}).status_code == 404
    assert client.patch(f"/api/v1/categories/{cat2.id}",
                        json={"name": "Cat1 Renamed"}).status_code == 409
    assert client.patch(f"/api/v1/categories/{cat2.id}",
                        json={"kind": "mercancia"}).status_code == 400


# ================================================================ S001-T8
def test_t8_ca1_create_item_validation(client, db_session):
    admin = _add_user(db_session, role="admin")
    merc = _make_category(db_session, name="Merc", kind="mercancia")
    enser = _make_category(db_session, name="Enser", kind="enser")
    loc = _make_location(db_session, name="Bodega")
    _login(client, email=admin.email)

    response = client.post("/api/v1/items", json={
        "name": "Tornillo", "price": 10.5, "serial_number": "SN1",
        "manufacturer": "ACME", "category_id": merc.id, "location_id": loc.id,
        "responsible_id": admin.id, "attributes": {"color": "red"}})
    assert response.status_code == 201
    body = response.get_json()
    assert body["name"] == "Tornillo"
    assert body["stock"] == 0
    assert body["status"] is None
    assert body["serial_number"] == "SN1"
    assert body["manufacturer"] == "ACME"
    assert body["attributes"] == {"color": "red"}

    response = client.post("/api/v1/items", json={"name": "Silla", "category_id": enser.id})
    assert response.status_code == 201
    assert response.get_json()["status"] == "activo"

    assert client.post("/api/v1/items", json={"category_id": merc.id}).status_code == 400
    assert client.post("/api/v1/items",
                       json={"name": "X", "category_id": merc.id, "price": -1}).status_code == 400
    assert client.post("/api/v1/items", json={"name": "X"}).status_code == 400
    assert client.post("/api/v1/items",
                       json={"name": "X", "category_id": 9999}).status_code == 404
    assert client.post("/api/v1/items",
                       json={"name": "X", "category_id": merc.id, "location_id": 9999}).status_code == 404
    assert client.post("/api/v1/items",
                       json={"name": "X", "category_id": merc.id, "responsible_id": 9999}).status_code == 404


def test_t8_ca2_list_items_filters_search_pagination(client, db_session):
    admin = _add_user(db_session, role="admin")
    merc = _make_category(db_session, name="Merc", kind="mercancia")
    enser = _make_category(db_session, name="Enser", kind="enser")
    loc = _make_location(db_session, name="Bodega")

    _make_item(db_session, category=merc, name="Tornillo",
               serial_number="SN-001", manufacturer="ACME")
    _make_item(db_session, category=merc, name="Martillo",
               serial_number="SN-002", manufacturer="ToolCo", location=loc)
    _make_item(db_session, category=enser, name="Silla", serial_number="SN-003")

    _login(client, email=admin.email)

    response = client.get("/api/v1/items?kind=mercancia")
    body = response.get_json()
    assert body["total"] == 2
    assert all(item["kind"] == "mercancia" for item in body["items"])

    response = client.get("/api/v1/items?q=tornillo")
    body = response.get_json()
    assert body["total"] == 1 and body["items"][0]["name"] == "Tornillo"

    response = client.get("/api/v1/items?q=SN-002")
    body = response.get_json()
    assert body["total"] == 1 and body["items"][0]["name"] == "Martillo"

    response = client.get("/api/v1/items?q=toolco")
    body = response.get_json()
    assert body["total"] == 1 and body["items"][0]["manufacturer"] == "ToolCo"

    response = client.get(f"/api/v1/items?location_id={loc.id}")
    assert response.get_json()["total"] == 1
    assert response.get_json()["items"][0]["name"] == "Martillo"

    response = client.get("/api/v1/items?page=1&page_size=2")
    body = response.get_json()
    assert body["page"] == 1 and body["page_size"] == 2
    assert body["total"] == 3 and len(body["items"]) == 2

    response = client.get("/api/v1/items?page=2&page_size=2")
    assert len(response.get_json()["items"]) == 1

    assert client.get("/api/v1/items?page_size=101").status_code == 400
    assert client.get("/api/v1/items?page_size=0").status_code == 400


def test_t8_ca3_patch_item_no_stock_change(client, db_session):
    admin = _add_user(db_session, role="admin")
    merc = _make_category(db_session, name="Merc", kind="mercancia")
    item = _make_item(db_session, category=merc, name="Tornillo")
    _login(client, email=admin.email)

    response = client.patch(f"/api/v1/items/{item.id}",
                            json={"name": "Tornillo A2", "attributes": {"color": "blue"},
                                  "active": False})
    assert response.status_code == 200
    body = response.get_json()
    assert body["name"] == "Tornillo A2"
    assert body["attributes"] == {"color": "blue"}
    assert body["active"] is False

    assert client.patch(f"/api/v1/items/{item.id}", json={"stock": 99}).status_code == 400
    assert db_session.get(Item, item.id).stock == 0

    assert client.patch(f"/api/v1/items/{item.id}", json={}).status_code == 400
    assert client.patch("/api/v1/items/9999", json={"name": "X"}).status_code == 404


def test_t8_ca4_inactive_item_hidden_but_accessible(client, db_session):
    admin = _add_user(db_session, role="admin")
    merc = _make_category(db_session, name="Merc", kind="mercancia")
    item = _make_item(db_session, category=merc, name="Oculto")
    _login(client, email=admin.email)

    client.patch(f"/api/v1/items/{item.id}", json={"active": False})

    assert client.get("/api/v1/items").get_json()["total"] == 0
    assert client.get("/api/v1/items?active=false").get_json()["total"] == 1
    assert client.get(f"/api/v1/items/{item.id}").status_code == 200


# ================================================================ S001-T9
def test_t9_ca1_movement_validation(client, db_session):
    admin = _add_user(db_session, role="admin")
    merc = _make_category(db_session, name="Merc", kind="mercancia")
    loc = _make_location(db_session, name="Bodega")
    item = _make_item(db_session, category=merc, name="Tornillo", location=loc)
    _login(client, email=admin.email)
    url = f"/api/v1/items/{item.id}/movements"

    assert client.post(url, json={"type": "sideways", "quantity": 1, "reason": "r"}).status_code == 400
    assert client.post(url, json={"type": "in", "quantity": 1.5, "reason": "r"}).status_code == 400
    assert client.post(url, json={"type": "in", "quantity": True, "reason": "r"}).status_code == 400
    assert client.post(url, json={"type": "in", "quantity": 0, "reason": "r"}).status_code == 400
    assert client.post(url, json={"type": "in", "quantity": -1, "reason": "r"}).status_code == 400
    assert client.post(url, json={"type": "in", "quantity": 1, "reason": ""}).status_code == 400
    assert client.post(url, json={"type": "in", "quantity": 1}).status_code == 400
    assert client.post(url, json={
        "type": "in", "quantity": 1, "reason": "r", "location_id": 9999}).status_code == 404


def test_t9_ca2_in_then_out_and_history(client, db_session):
    admin = _add_user(db_session, role="admin")
    merc = _make_category(db_session, name="Merc", kind="mercancia")
    loc = _make_location(db_session, name="Bodega")
    item = _make_item(db_session, category=merc, name="Tornillo")
    _login(client, email=admin.email)
    url = f"/api/v1/items/{item.id}/movements"

    r1 = client.post(url, json={"type": "in", "quantity": 10, "reason": "compra",
                                "location_id": loc.id})
    assert r1.status_code == 201 and r1.get_json()["stock"] == 10
    r2 = client.post(url, json={"type": "out", "quantity": 4, "reason": "venta",
                                "location_id": loc.id})
    assert r2.status_code == 201 and r2.get_json()["stock"] == 6

    assert db_session.get(Item, item.id).stock == 6

    response = client.get(url)
    body = response.get_json()
    assert body["total"] == 2
    assert body["page"] == 1 and body["page_size"] == 25
    movements = body["movements"]
    assert [m["type"] for m in movements] == ["in", "out"]
    for movement in movements:
        assert movement["user"]["name"] == admin.name
        assert movement["created_at"] is not None
        assert movement["location"]["name"] == "Bodega"
        assert movement["reason"] in ("compra", "venta")


def test_t9_ca3_out_over_stock_409_no_row(client, db_session):
    admin = _add_user(db_session, role="admin")
    merc = _make_category(db_session, name="Merc", kind="mercancia")
    item = _make_item(db_session, category=merc, name="Tornillo")
    _login(client, email=admin.email)
    url = f"/api/v1/items/{item.id}/movements"

    client.post(url, json={"type": "in", "quantity": 6, "reason": "compra"})
    assert db_session.get(Item, item.id).stock == 6
    before = db_session.query(Movement).count()

    response = client.post(url, json={"type": "out", "quantity": 10, "reason": "venta"})
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "stock_insufficient"
    assert db_session.get(Item, item.id).stock == 6
    assert db_session.query(Movement).count() == before


def test_t9_ca4_service_uses_row_lock():
    source = (ROOT / "hootsitp" / "services" / "movements.py").read_text(encoding="utf-8")
    assert ".with_for_update()" in source


def _is_postgres():
    return os.environ.get("TEST_DATABASE_URL", "").startswith(("postgresql", "postgres"))


@pytest.mark.skipif(not _is_postgres(), reason="ESC-009 requiere PostgreSQL (TEST_DATABASE_URL)")
def test_t9_ca4_concurrent_withdrawals_esc009():
    database_url = os.environ["TEST_DATABASE_URL"]

    setup_app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": database_url,
                            "SECRET_KEY": "test", "BCRYPT_LOG_ROUNDS": 4})
    with setup_app.app_context():
        db.drop_all()
        db.create_all()
        admin = User(name="Admin", email="concurrent@example.com",
                     password_hash=hash_password(PASSWORD), role="admin")
        cat = Category(name="Concurrent", kind="mercancia")
        db.session.add_all([admin, cat])
        db.session.commit()
        item = Item(name="Stock5", category_id=cat.id, stock=5)
        db.session.add(item)
        db.session.commit()
        item_id = item.id

    results = []
    barrier = threading.Barrier(2)

    def worker():
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": database_url,
                          "SECRET_KEY": "test", "BCRYPT_LOG_ROUNDS": 4})
        client = app.test_client()
        client.post("/api/v1/auth/login",
                    json={"email": "concurrent@example.com", "password": PASSWORD})
        barrier.wait()
        response = client.post(f"/api/v1/items/{item_id}/movements",
                               json={"type": "out", "quantity": 4, "reason": "concurrent"})
        results.append(response.status_code)

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(results) == [201, 409]
    with setup_app.app_context():
        assert db.session.get(Item, item_id).stock == 1


def test_t9_ca5_movement_on_enser_400(client, db_session):
    admin = _add_user(db_session, role="admin")
    enser = _make_category(db_session, name="Enser", kind="enser")
    item = _make_item(db_session, category=enser, name="Silla")
    _login(client, email=admin.email)
    response = client.post(f"/api/v1/items/{item.id}/movements",
                           json={"type": "in", "quantity": 1, "reason": "r"})
    assert response.status_code == 400


# ============================================================ defectos
@pytest.mark.xfail(strict=True, reason="D-001")
def test_defect_d001_patch_restricted_to_spec_fields(client, db_session):
    """La spec (línea 78) limita PATCH /api/v1/items/<id> a campos base +
    attributes + active. `status` (y `category_id`/`location_id`/
    `responsible_id`) no forman parte del contrato editable, por lo que deben
    rechazarse con 400 igual que `stock`. El código actual los acepta y muta el
    artículo, permitiendo cambiar el estado de ciclo de vida de un enser sin
    registro en el historial (RF-008) y cambiar la naturaleza (kind) del item.
    """
    admin = _add_user(db_session, role="admin")
    merc = _make_category(db_session, name="Merc", kind="mercancia")
    enser = _make_category(db_session, name="Enser", kind="enser")
    item = _make_item(db_session, category=enser, name="Silla")
    item.status = "activo"
    db_session.commit()
    _login(client, email=admin.email)

    response = client.patch(f"/api/v1/items/{item.id}", json={"status": "de_baja"})
    assert response.status_code == 400
    assert db_session.get(Item, item.id).status == "activo"

    response = client.patch(f"/api/v1/items/{item.id}", json={"category_id": merc.id})
    assert response.status_code == 400
