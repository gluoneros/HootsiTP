import os
from concurrent.futures import ThreadPoolExecutor

import pytest

from hootsitp.auth.security import hash_password
from hootsitp.extensions import db
from hootsitp.models import Category, Item, Location, Movement, User


PASSWORD = "correct horse battery staple"


@pytest.fixture
def movement_setup(db_session):
    user = User(name="Operador", email="movimientos@example.com", password_hash=hash_password(PASSWORD), role="operador")
    merchandise = Category(name="Cables", kind="mercancia")
    enser_category = Category(name="Silla", kind="enser")
    location = Location(name="Bodega")
    db_session.add_all([user, merchandise, enser_category, location])
    db_session.flush()
    item = Item(name="Cable", price=1, category_id=merchandise.id, stock=0, attributes={})
    enser = Item(name="Silla", price=1, category_id=enser_category.id, status="activo", stock=0, attributes={})
    db_session.add_all([item, enser])
    db_session.commit()
    return user, item, enser, location


def login(client, user):
    response = client.post("/api/v1/auth/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 200


def test_merchandise_in_out_and_paginated_history(client, db_session, movement_setup):
    user, item, _, location = movement_setup
    login(client, user)
    first = client.post(f"/api/v1/items/{item.id}/movements", json={
        "type": "in", "quantity": 10, "reason": "Compra", "location_id": location.id,
    })
    second = client.post(f"/api/v1/items/{item.id}/movements", json={
        "type": "out", "quantity": 4, "reason": "Entrega", "location_id": location.id,
    })
    assert first.status_code == second.status_code == 201
    assert second.get_json()["stock"] == 6
    history = client.get(f"/api/v1/items/{item.id}/movements?page=1&page_size=1").get_json()
    assert (history["total"], history["page"], history["page_size"]) == (2, 1, 1)
    assert history["movements"][0]["reason"] == "Compra"
    assert history["movements"][0]["user"]["id"] == user.id
    assert history["movements"][0]["created_at"]
    assert history["movements"][0]["location"] == {"id": location.id, "name": "Bodega"}
    complete = client.get(f"/api/v1/items/{item.id}/movements?page_size=10").get_json()
    assert [row["type"] for row in complete["movements"]] == ["in", "out"]
    assert db_session.get(Item, item.id).stock == 6


@pytest.mark.parametrize("payload", [
    {"type": "bad", "quantity": 1, "reason": "x"},
    {"type": "in", "quantity": 0, "reason": "x"},
    {"type": "in", "quantity": -1, "reason": "x"},
    {"type": "in", "quantity": 1.5, "reason": "x"},
    {"type": "in", "quantity": True, "reason": "x"},
    {"type": "in", "quantity": 1, "reason": "  "},
])
def test_invalid_movement_payloads_return_uniform_400(client, movement_setup, payload):
    user, item, _, _ = movement_setup
    login(client, user)
    response = client.post(f"/api/v1/items/{item.id}/movements", json=payload)
    assert response.status_code == 400
    assert set(response.get_json()["error"]) == {"code", "message", "details"}


def test_location_not_found_and_enser_rejected(client, movement_setup):
    user, item, enser, _ = movement_setup
    login(client, user)
    response = client.post(f"/api/v1/items/{item.id}/movements", json={
        "type": "in", "quantity": 1, "reason": "Compra", "location_id": 999,
    })
    assert response.status_code == 404
    assert client.post(f"/api/v1/items/{enser.id}/movements", json={
        "type": "in", "quantity": 1, "reason": "Compra",
    }).status_code == 400


def test_insufficient_stock_rolls_back_without_history(client, db_session, movement_setup):
    user, item, _, _ = movement_setup
    item.stock = 6
    db_session.commit()
    login(client, user)
    response = client.post(f"/api/v1/items/{item.id}/movements", json={
        "type": "out", "quantity": 10, "reason": "Entrega",
    })
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "stock_insufficient"
    assert db_session.get(Item, item.id).stock == 6
    assert db_session.query(Movement).filter_by(item_id=item.id).count() == 0


def test_history_survives_item_deactivation(client, db_session, movement_setup):
    user, item, _, _ = movement_setup
    login(client, user)
    assert client.post(f"/api/v1/items/{item.id}/movements", json={
        "type": "in", "quantity": 2, "reason": "Recepción",
    }).status_code == 201
    assert client.patch(f"/api/v1/items/{item.id}", json={"active": False}).status_code == 200
    history = client.get(f"/api/v1/items/{item.id}/movements").get_json()
    assert history["total"] == 1
    assert history["movements"][0]["reason"] == "Recepción"


@pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL", "").startswith(("postgresql://", "postgresql+")),
    reason="ESC-009 requires TEST_DATABASE_URL pointing to PostgreSQL",
)
def test_concurrent_withdrawals_serialize_on_postgres(app, movement_setup):
    user, item, _, _ = movement_setup
    with app.app_context():
        user_id = user.id
        item_id = item.id
        db.session.get(Item, item_id).stock = 5
        db.session.commit()

    def withdraw():
        client = app.test_client()
        with client.session_transaction() as session:
            session["user_id"] = user_id
        return client.post(f"/api/v1/items/{item_id}/movements", json={
            "type": "out", "quantity": 4, "reason": "Concurrencia",
        }).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: withdraw(), range(2)))
    assert sorted(results) == [201, 409]
    with app.app_context():
        assert db.session.get(Item, item_id).stock == 1
