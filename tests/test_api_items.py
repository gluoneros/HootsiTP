import pytest

from hootsitp.auth.security import hash_password
from hootsitp.models import Category, Item, Location, User


PASSWORD = "correct horse battery staple"


@pytest.fixture
def user(db_session):
    record = User(name="Operador", email="operador@example.com", password_hash=hash_password(PASSWORD), role="operador")
    db_session.add(record)
    db_session.commit()
    return record


@pytest.fixture
def category(db_session):
    record = Category(name="Cables", kind="mercancia")
    db_session.add(record)
    db_session.commit()
    return record


def login(client, user):
    response = client.post("/api/v1/auth/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 200


def test_create_item_validates_and_initializes_defaults(client, db_session, user, category):
    assert client.post("/api/v1/items", json={}).status_code == 401
    login(client, user)
    bad = client.post("/api/v1/items", json={"name": "Cable", "category_id": category.id, "price": -0.01})
    assert bad.status_code == 400
    assert set(bad.get_json()["error"]) == {"code", "message", "details"}
    assert client.post("/api/v1/items", json={"name": "Cable", "price": 1, "category_id": 999}).status_code == 404
    response = client.post("/api/v1/items", json={"name": "Cable", "price": 12.5, "category_id": category.id})
    assert response.status_code == 201
    assert response.get_json()["stock"] == 0
    assert response.get_json()["attributes"] == {}
    assert response.get_json()["price"] == 12.5
    enser = Category(name="Silla", kind="enser")
    db_session.add(enser)
    db_session.commit()
    response = client.post("/api/v1/items", json={"name": "Silla", "category_id": enser.id})
    assert response.status_code == 201
    assert response.get_json()["status"] == "activo"


@pytest.mark.parametrize("payload", [
    {"name": " ", "category_id": 1},
    {"name": "Cable", "category_id": 1, "price": True},
    {"name": "Cable", "category_id": 1, "price": "1.25"},
    {"name": "Cable", "category_id": 1, "attributes": []},
    {"name": "Cable", "category_id": 1, "location_id": 999},
    {"name": "Cable", "category_id": 1, "responsible_id": 999},
])
def test_create_item_rejects_invalid_payload(client, db_session, user, category, payload):
    login(client, user)
    response = client.post("/api/v1/items", json=payload)
    assert response.status_code in {400, 404}
    assert set(response.get_json()["error"]) == {"code", "message", "details"}


def test_list_filters_search_and_exact_pagination(client, db_session, user, category):
    other_category = Category(name="Muebles", kind="enser")
    location = Location(name="Bodega")
    db_session.add_all([other_category, location])
    db_session.commit()
    for i in range(5):
        db_session.add(Item(name=f"Cable {i}", price=1, category_id=category.id, location_id=location.id,
                            serial_number=f"SN-{i}", manufacturer="Acme", attributes={}, stock=0))
    db_session.add(Item(name="Mesa", price=2, category_id=other_category.id, status="activo", attributes={}, stock=0))
    db_session.commit()
    login(client, user)

    response = client.get("/api/v1/items?page=2&page_size=2&kind=mercancia&category_id=1&location_id=1&q=sn-")
    body = response.get_json()
    assert response.status_code == 200
    assert (body["total"], body["page"], body["page_size"], len(body["items"])) == (5, 2, 2, 2)
    assert client.get("/api/v1/items?q=ACME").get_json()["total"] == 5
    assert client.get("/api/v1/items?status=activo").get_json()["total"] == 1
    assert client.get("/api/v1/items?page_size=101").status_code == 400
    assert client.get("/api/v1/items?page=nope").status_code == 400


def test_patch_soft_deactivation_and_get_by_id(client, db_session, user, category):
    item = Item(name="Cable", price=1, category_id=category.id, attributes={"color": "azul"}, stock=4)
    db_session.add(item)
    db_session.commit()
    login(client, user)
    response = client.patch(f"/api/v1/items/{item.id}", json={"name": "Cableado", "attributes": {"color": "rojo"}, "active": False})
    assert response.status_code == 200
    assert response.get_json()["active"] is False
    assert client.get("/api/v1/items").get_json()["total"] == 0
    assert client.get(f"/api/v1/items/{item.id}").get_json()["name"] == "Cableado"
    assert client.get("/api/v1/items?active=false").get_json()["total"] == 1
    forbidden = client.patch(f"/api/v1/items/{item.id}", json={"stock": 0})
    assert forbidden.status_code == 400
    assert db_session.query(Item).count() == 1


def test_item_not_found(client, user):
    login(client, user)
    assert client.get("/api/v1/items/999").status_code == 404
    assert client.patch("/api/v1/items/999", json={"name": "X"}).status_code == 404
