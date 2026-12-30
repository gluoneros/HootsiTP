import pytest

from hootsitp.auth.security import hash_password
from hootsitp.extensions import db
from hootsitp.models import Category, Item, Location, Movement, User

PASSWORD = "correct horse battery staple"


@pytest.fixture
def enser_setup(db_session):
    operador = User(name="Operador", email="op@example.com", password_hash=hash_password(PASSWORD), role="operador")
    admin = User(name="Admin", email="admin@example.com", password_hash=hash_password(PASSWORD), role="admin")
    enser_category = Category(name="Mobiliario", kind="enser")
    merchandise = Category(name="Cables", kind="mercancia")
    bodega = Location(name="Bodega Central")
    taller = Location(name="Taller")
    db_session.add_all([operador, admin, enser_category, merchandise, bodega, taller])
    db_session.flush()
    enser = Item(name="Silla", price=1, category_id=enser_category.id, status="activo", stock=0, attributes={})
    merchandise_item = Item(name="Cable", price=1, category_id=merchandise.id, stock=0, attributes={})
    db_session.add_all([enser, merchandise_item])
    db_session.commit()
    return {
        "operador": operador,
        "admin": admin,
        "enser": enser,
        "merchandise": merchandise_item,
        "bodega": bodega,
        "taller": taller,
    }


def login(client, user):
    response = client.post("/api/v1/auth/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 200


@pytest.mark.parametrize("payload", [
    {"event": "estado", "status": "desgastado", "reason": "x", "extra": 1},
    {"event": "estado", "status": "desgastado", "reason": "x", "type": "in"},
    {"event": "estado", "status": "desgastado", "reason": "x", "quantity": 1},
    {"event": "mal", "reason": "x"},
    {"event": "estado", "reason": "x"},
    {"event": "reasignacion", "reason": "x"},
    {"event": "estado", "status": "desgastado"},
    {"event": "estado", "status": "desgastado", "reason": "   "},
])
def test_enser_unknown_or_merchandise_fields_return_400(client, enser_setup, payload):
    login(client, enser_setup["operador"])
    response = client.post(f"/api/v1/items/{enser_setup['enser'].id}/movements", json=payload)
    assert response.status_code == 400
    assert set(response.get_json()["error"]) == {"code", "message", "details"}


def test_event_on_merchandise_returns_400(client, enser_setup):
    login(client, enser_setup["operador"])
    response = client.post(f"/api/v1/items/{enser_setup['merchandise'].id}/movements", json={
        "event": "estado", "status": "desgastado", "reason": "x",
    })
    assert response.status_code == 400


def test_enser_movement_requires_session_and_existing_item(client, enser_setup):
    client.post(f"/api/v1/items/{enser_setup['enser'].id}/movements", json={
        "event": "baja", "reason": "x",
    })
    assert client.post(f"/api/v1/items/{enser_setup['enser'].id}/movements", json={
        "event": "baja", "reason": "x",
    }).status_code == 401
    login(client, enser_setup["operador"])
    assert client.post("/api/v1/items/999/movements", json={
        "event": "baja", "reason": "x",
    }).status_code == 404


def test_enser_history_is_chronological_with_full_fields(client, db_session, enser_setup):
    enser = enser_setup["enser"]
    login(client, enser_setup["operador"])
    assert client.post(f"/api/v1/items/{enser.id}/movements", json={
        "event": "estado", "status": "desgastado", "reason": "Falla de bisagra",
    }).status_code == 201
    assert client.post(f"/api/v1/items/{enser.id}/movements", json={
        "event": "reasignacion", "location_id": enser_setup["taller"].id,
        "responsible_id": enser_setup["admin"].id, "reason": "Al taller",
    }).status_code == 201
    assert client.post(f"/api/v1/items/{enser.id}/movements", json={
        "event": "baja", "reason": "Irreparable",
    }).status_code == 201
    history = client.get(f"/api/v1/items/{enser.id}/movements").get_json()
    assert history["total"] == 3
    first, second, third = history["movements"]
    assert [row["event"] for row in history["movements"]] == ["estado", "reasignacion", "baja"]
    assert first["status"] == "desgastado" and first["reason"] == "Falla de bisagra"
    assert second["location"] == {"id": enser_setup["taller"].id, "name": "Taller"}
    assert second["responsible"] == {"id": enser_setup["admin"].id, "name": "Admin"}
    assert second["responsible_id"] == enser_setup["admin"].id
    assert third["status"] == "de_baja"
    for row in history["movements"]:
        assert row["user"]["id"] == enser_setup["operador"].id
        assert row["created_at"]


def test_enser_201_response_includes_resulting_state(client, enser_setup):
    enser = enser_setup["enser"]
    login(client, enser_setup["operador"])
    response = client.post(f"/api/v1/items/{enser.id}/movements", json={
        "event": "estado", "status": "desgastado",
        "location_id": enser_setup["taller"].id,
        "responsible_id": enser_setup["admin"].id,
        "reason": "Falla de bisagra",
    })
    assert response.status_code == 201
    body = response.get_json()
    assert body["movement"]["id"]
    assert body["status"] == "desgastado"
    assert body["location_id"] == enser_setup["taller"].id
    assert body["responsible_id"] == enser_setup["admin"].id
    assert body["active"] is True


def test_baja_is_logical_and_preserves_history(client, db_session, enser_setup):
    enser = enser_setup["enser"]
    login(client, enser_setup["operador"])
    response = client.post(f"/api/v1/items/{enser.id}/movements", json={
        "event": "baja", "reason": "Bisagra irreparable",
    })
    assert response.status_code == 201
    body = response.get_json()
    assert body["movement"]["event"] == "baja"
    assert body["movement"]["status"] == "de_baja"
    assert body["movement"]["reason"] == "Bisagra irreparable"
    item = db_session.get(Item, enser.id)
    assert item.status == "de_baja"
    assert item.active is False

    listed = client.get("/api/v1/items").get_json()
    assert all(row["id"] != enser.id for row in listed["items"])
    fetched = client.get(f"/api/v1/items/{enser.id}")
    assert fetched.status_code == 200
    assert fetched.get_json()["active"] is False
    history = client.get(f"/api/v1/items/{enser.id}/movements").get_json()
    assert history["total"] == 1
    assert history["movements"][0]["event"] == "baja"
    assert history["movements"][0]["status"] == "de_baja"


def test_reasignacion_updates_only_sent_refs_and_keeps_status(client, db_session, enser_setup):
    enser = enser_setup["enser"]
    db.session.add(Location(name="Almacen"))
    db_session.commit()
    login(client, enser_setup["operador"])
    response = client.post(f"/api/v1/items/{enser.id}/movements", json={
        "event": "reasignacion", "responsible_id": enser_setup["admin"].id,
        "reason": "Traslado a nuevo responsable",
    })
    assert response.status_code == 201
    body = response.get_json()
    assert body["movement"]["event"] == "reasignacion"
    assert body["movement"]["status"] is None
    assert body["movement"]["responsible_id"] == enser_setup["admin"].id
    assert body["movement"]["location"] is None
    item = db_session.get(Item, enser.id)
    assert item.status == "activo"
    assert item.responsible_id == enser_setup["admin"].id
    assert item.location_id is None
    assert db_session.query(Movement).filter_by(item_id=enser.id).one().event == "reasignacion"


def test_reasignacion_rejects_status_and_unknown_refs(client, db_session, enser_setup):
    enser = enser_setup["enser"]
    login(client, enser_setup["operador"])
    response = client.post(f"/api/v1/items/{enser.id}/movements", json={
        "event": "reasignacion", "status": "desgastado", "reason": "x",
    })
    assert response.status_code == 400
    assert db_session.query(Movement).filter_by(item_id=enser.id).count() == 0
    response = client.post(f"/api/v1/items/{enser.id}/movements", json={
        "event": "reasignacion", "location_id": 999, "reason": "x",
    })
    assert response.status_code == 404
    response = client.post(f"/api/v1/items/{enser.id}/movements", json={
        "event": "reasignacion", "responsible_id": 999, "reason": "x",
    })
    assert response.status_code == 404
    assert db_session.get(Item, enser.id).status == "activo"
    assert db_session.query(Movement).filter_by(item_id=enser.id).count() == 0


def test_esc007_estado_applies_status_location_and_reason_in_one_event(client, db_session, enser_setup):
    login(client, enser_setup["operador"])
    response = client.post(f"/api/v1/items/{enser_setup['enser'].id}/movements", json={
        "event": "estado", "status": "desgastado",
        "location_id": enser_setup["taller"].id,
        "reason": "Falla de bisagra",
    })
    assert response.status_code == 201
    item = db_session.get(Item, enser_setup["enser"].id)
    assert item.status == "desgastado"
    assert item.location_id == enser_setup["taller"].id
    movement = db_session.query(Movement).filter_by(item_id=item.id).one()
    assert movement.event == "estado"
    assert movement.status == "desgastado"
    assert movement.location_id == enser_setup["taller"].id
    assert movement.reason == "Falla de bisagra"
    assert movement.user_id == enser_setup["operador"].id
    assert movement.created_at is not None


def test_estado_event_accepts_responsible_id(client, db_session, enser_setup):
    login(client, enser_setup["operador"])
    response = client.post(f"/api/v1/items/{enser_setup['enser'].id}/movements", json={
        "event": "estado", "status": "activo", "responsible_id": enser_setup["admin"].id,
        "reason": "Reasignado tras revisión",
    })
    assert response.status_code == 201
    assert db_session.get(Item, enser_setup["enser"].id).responsible_id == enser_setup["admin"].id
    assert db_session.get(Movement, response.get_json()["movement"]["id"]).responsible_id == enser_setup["admin"].id


def test_admin_and_operador_can_register_enser_status_event(client, db_session, enser_setup):
    login(client, enser_setup["admin"])
    response = client.post(f"/api/v1/items/{enser_setup['enser'].id}/movements", json={
        "event": "estado", "status": "desgastado", "reason": "Falla de bisagra",
    })
    assert response.status_code == 201
    login(client, enser_setup["operador"])
    response = client.post(f"/api/v1/items/{enser_setup['enser'].id}/movements", json={
        "event": "estado", "status": "activo", "reason": "Reparado",
    })
    assert response.status_code == 201
    assert db_session.get(Item, enser_setup["enser"].id).status == "activo"