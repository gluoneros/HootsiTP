"""Recorridos E2E del MVP sobre la factory y el test client reales."""

from pathlib import Path

import pytest

from hootsitp.auth.security import hash_password
from hootsitp.models import Category, CategoryField, Item, Location, Movement, User


ROOT = Path(__file__).resolve().parents[1]
PASSWORD = "e2e-test-password"


@pytest.fixture
def escenario(db_session):
    admin = User(name="Admin E2E", email="admin-e2e@example.test",
                 password_hash=hash_password(PASSWORD), role="admin", active=True)
    operador = User(name="Operador E2E", email="operador-e2e@example.test",
                    password_hash=hash_password(PASSWORD), role="operador", active=True)
    bodega = Location(name="Bodega Central E2E", area="Principal", active=True)
    taller = Location(name="Taller E2E", area="Operaciones", active=True)
    db_session.add_all([admin, operador, bodega, taller])
    db_session.commit()
    return {"admin": admin, "operador": operador, "bodega": bodega, "taller": taller}


def _login(client, user):
    response = client.post("/api/v1/auth/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 200


def test_escenarios_e2e_mvp(client, db_session, escenario):
    admin, operador = escenario["admin"], escenario["operador"]

    # ESC-001: la API rechaza y la web dirige al login.
    assert client.get("/api/v1/items").status_code == 401
    web = client.get("/items")
    assert web.status_code == 302 and web.headers["Location"].endswith("/login")

    _login(client, operador)
    category_count, user_count = Category.query.count(), User.query.count()
    assert client.post("/api/v1/categories", json={"name": "No autorizado", "kind": "enser"}).status_code == 403
    assert client.post("/api/v1/users", json={"name": "No autorizado", "email": "no@example.test",
                                              "password": PASSWORD, "role": "operador"}).status_code == 403
    assert client.get("/admin/categories").status_code == 403
    assert client.post("/admin/categories", data={"name": "No autorizado", "kind": "enser"}).status_code == 403
    db_session.expire_all()
    assert Category.query.count() == category_count and User.query.count() == user_count

    # ESC-003: categoría/campo vía API, validación y alta desde ambas interfaces.
    _login(client, admin)
    response = client.post("/api/v1/categories", json={"name": "Laptops", "kind": "enser"})
    assert response.status_code == 201
    category_id = response.get_json()["id"]
    response = client.post(f"/api/v1/categories/{category_id}/fields", json={
        "key": "ram_gb", "label": "RAM (GB)", "type": "number", "required": True,
    })
    assert response.status_code == 201
    item_payload = {"name": "Laptop E2E", "price": 1200, "category_id": category_id,
                    "location_id": escenario["bodega"].id}
    assert client.post("/api/v1/items", json=item_payload).status_code == 400
    assert client.post("/api/v1/items", json={**item_payload, "attributes": {"ram_gb": "mucho"}}).status_code == 400
    response = client.post("/api/v1/items", json={**item_payload, "attributes": {"ram_gb": 16}})
    assert response.status_code == 201
    laptop_id = response.get_json()["id"]
    form = client.get(f"/items/new?category_id={category_id}")
    assert form.status_code == 200 and b'name="attribute:ram_gb"' in form.data
    for value in ("", "mucho"):
        response = client.post("/items/new", data={**item_payload, "category_id": str(category_id),
                                                    "attribute:ram_gb": value})
        assert response.status_code == 400
    response = client.post("/items/new", data={**item_payload, "category_id": str(category_id),
                                                "attribute:ram_gb": "32"})
    assert response.status_code == 303

    # ESC-004: desactivar oculta del alta y preserva el valor histórico.
    field = CategoryField.query.filter_by(category_id=category_id, key="ram_gb").one()
    assert client.patch(f"/api/v1/categories/{category_id}/fields/{field.id}",
                        json={"active": False}).status_code == 200
    assert b'attribute:ram_gb' not in client.get(f"/items/new?category_id={category_id}").data
    assert client.get(f"/api/v1/items/{laptop_id}").get_json()["attributes"]["ram_gb"] == 16
    assert b"16" in client.get(f"/items/{laptop_id}").data

    # ESC-005/006: entradas y salidas mantienen saldo y un 409 no crea movimiento.
    _login(client, admin)
    merchandise = client.post("/api/v1/categories", json={"name": "Cables E2E", "kind": "mercancia"}).get_json()
    _login(client, operador)
    cable = client.post("/api/v1/items", json={"name": "Cable E2E", "category_id": merchandise["id"],
                                               "location_id": escenario["bodega"].id}).get_json()
    movement_url = f"/api/v1/items/{cable['id']}/movements"
    common = {"reason": "Recepción E2E", "location_id": escenario["bodega"].id}
    assert client.post(movement_url, json={**common, "type": "in", "quantity": 10}).status_code == 201
    assert client.post(movement_url, json={**common, "type": "out", "quantity": 4}).status_code == 201
    assert client.get(f"/api/v1/items/{cable['id']}").get_json()["stock"] == 6
    before = Movement.query.filter_by(item_id=cable["id"]).count()
    assert client.post(movement_url, json={**common, "type": "out", "quantity": 10}).status_code == 409
    assert b"stock" in client.post(f"/items/{cable['id']}/movements", data={
        "type": "out", "quantity": "10", "reason": "Exceso", "location_id": str(escenario["bodega"].id),
    }).data.lower()
    assert Movement.query.filter_by(item_id=cable["id"]).count() == before
    assert client.get(f"/api/v1/items/{cable['id']}").get_json()["stock"] == 6
    history = client.get(f"/api/v1/items/{cable['id']}/movements").get_json()
    assert history["total"] == 2
    assert all(row["user"]["id"] == operador.id and row["created_at"] and row["location"] for row in history["movements"])

    # ESC-007: cambio de estado y reasignación enlazados, con historial.
    assert client.post(f"/api/v1/items/{laptop_id}/movements", json={
        "event": "estado", "status": "desgastado", "location_id": escenario["taller"].id,
        "responsible_id": operador.id, "reason": "Falla de bisagra",
    }).status_code == 201
    assert client.post(f"/api/v1/items/{laptop_id}/movements", json={
        "event": "reasignacion", "location_id": escenario["bodega"].id,
        "responsible_id": admin.id, "reason": "Retorno a bodega",
    }).status_code == 201
    laptop = client.get(f"/api/v1/items/{laptop_id}").get_json()
    assert laptop["status"] == "desgastado" and laptop["location_id"] == escenario["bodega"].id
    enser_history = client.get(f"/api/v1/items/{laptop_id}/movements").get_json()
    assert enser_history["total"] == 2
    assert [row["event"] for row in enser_history["movements"]] == ["estado", "reasignacion"]
    assert enser_history["movements"][0]["reason"] == "Falla de bisagra"

    # ESC-008: baja lógica, listado activo la excluye y detalle/historial persisten.
    assert client.patch(f"/api/v1/items/{laptop_id}", json={"active": False}).status_code == 200
    assert all(row["id"] != laptop_id for row in client.get("/api/v1/items").get_json()["items"])
    assert client.get(f"/api/v1/items/{laptop_id}").get_json()["active"] is False
    assert client.get(f"/api/v1/items/{laptop_id}/movements").get_json()["total"] == 2

    # ESC-010: métodos GET de borrado no mutan el artículo.
    for url in (f"/delete/{cable['id']}", f"/api/v1/items/{cable['id']}/delete"):
        assert client.get(url).status_code in (404, 405)
    assert client.get(f"/api/v1/items/{cable['id']}").get_json()["active"] is True


def test_esc011_configuracion_postgres_entrypoint_y_secretos_versionados():
    compose = (ROOT / "docker-compose.yml").read_text()
    entrypoint = (ROOT / "docker-entrypoint.sh").read_text()
    dockerfile = (ROOT / "Dockerfile").read_text()
    env_example = (ROOT / ".env.example").read_text()
    tracked = __import__("subprocess").run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines()
    assert "postgres:16-alpine" in compose and "mysql" not in compose.lower()
    assert "flask --app wsgi db upgrade" in entrypoint and "bootstrap-admin" in entrypoint
    assert "gunicorn" in dockerfile and "debug=True" not in dockerfile
    assert "replace_with" in env_example
    assert all(Path(path).name != ".env" for path in tracked)

