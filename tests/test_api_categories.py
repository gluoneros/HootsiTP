import pytest

from hootsitp.auth.security import hash_password
from hootsitp.models import Category, CategoryField, User


PASSWORD = "correct horse battery staple"


def add_user(db_session, *, email, role):
    user = User(
        name=f"User {role}",
        email=email,
        password_hash=hash_password(PASSWORD),
        role=role,
        active=True,
    )
    db_session.add(user)
    db_session.commit()
    return user


def login(client, user):
    response = client.post("/api/v1/auth/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 200


@pytest.fixture
def admin(db_session):
    return add_user(db_session, email="admin@example.com", role="admin")


@pytest.fixture
def operador(db_session):
    return add_user(db_session, email="operador@example.com", role="operador")


def add_category(db_session, *, name, kind="mercancia", active=True):
    category = Category(name=name, kind=kind, active=active)
    db_session.add(category)
    db_session.commit()
    return category


def test_list_categories_requires_session(client, db_session):
    add_category(db_session, name="Cables")
    response = client.get("/api/v1/categories")
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "unauthorized"


@pytest.mark.parametrize("role", ["admin", "operador"])
def test_list_categories_allows_admin_and_operador_and_includes_fields(client, db_session, role):
    user = add_user(db_session, email=f"{role}@example.com", role=role)
    category = add_category(db_session, name="Cables")
    db_session.add(CategoryField(
        category_id=category.id,
        key="color",
        label="Color",
        type="text",
        required=False,
        options=None,
        active=True,
    ))
    db_session.commit()
    login(client, user)

    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    assert response.get_json() == [{
        "id": category.id,
        "name": "Cables",
        "kind": "mercancia",
        "active": True,
        "fields": [{
            "id": category.fields[0].id,
            "key": "color",
            "label": "Color",
            "type": "text",
            "required": False,
            "options": None,
            "active": True,
        }],
    }]


def test_list_categories_filters_kind_and_active(client, db_session, admin):
    merchandise = add_category(db_session, name="Cables", kind="mercancia", active=True)
    add_category(db_session, name="Sillas", kind="enser", active=True)
    inactive = add_category(db_session, name="Repuestos", kind="mercancia", active=False)
    login(client, admin)

    response = client.get("/api/v1/categories?kind=mercancia&active=true")
    assert response.status_code == 200
    assert [item["id"] for item in response.get_json()] == [merchandise.id]
    response = client.get("/api/v1/categories?kind=mercancia&active=false")
    assert response.status_code == 200
    assert [item["id"] for item in response.get_json()] == [inactive.id]
    assert client.get("/api/v1/categories?kind=bad").status_code == 400
    assert client.get("/api/v1/categories?active=maybe").status_code == 400


def test_create_category_requires_admin(client, db_session, operador):
    assert client.post("/api/v1/categories", json={"name": "Cables", "kind": "mercancia"}).status_code == 401
    login(client, operador)
    response = client.post("/api/v1/categories", json={"name": "Cables", "kind": "mercancia"})
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "forbidden"
    assert db_session.query(Category).count() == 0


@pytest.mark.parametrize("payload", [
    {}, {"name": "", "kind": "enser"}, {"name": "  ", "kind": "enser"},
    {"name": 123, "kind": "enser"}, {"name": "Cables"},
    {"name": "Cables", "kind": "bad"}, {"name": "Cables", "kind": 4},
    {"name": "Cables", "kind": "enser", "unknown": True}, [],
])
def test_create_category_validates_payload(client, admin, payload):
    login(client, admin)
    response = client.post("/api/v1/categories", json=payload)
    assert response.status_code == 400
    assert set(response.get_json()["error"]) == {"code", "message", "details"}


@pytest.mark.parametrize("kind", ["mercancia", "enser"])
def test_create_category_success_and_duplicate_conflict(client, db_session, admin, kind):
    login(client, admin)
    response = client.post("/api/v1/categories", json={"name": "Cables", "kind": kind})
    assert response.status_code == 201
    assert response.get_json() == {
        "id": 1, "name": "Cables", "kind": kind, "active": True, "fields": []
    }
    duplicate = client.post("/api/v1/categories", json={"name": "Cables", "kind": "enser"})
    assert duplicate.status_code == 409
    assert set(duplicate.get_json()["error"]) == {"code", "message", "details"}
    assert db_session.query(Category).count() == 1


def test_update_category_requires_admin(client, db_session, operador):
    category = add_category(db_session, name="Cables")
    assert client.patch(f"/api/v1/categories/{category.id}", json={"name": "X"}).status_code == 401
    login(client, operador)
    response = client.patch(f"/api/v1/categories/{category.id}", json={"name": "X"})
    assert response.status_code == 403
    db_session.refresh(category)
    assert category.name == "Cables"


def test_update_category_not_found(client, admin):
    login(client, admin)
    response = client.patch("/api/v1/categories/999", json={"name": "Nueva"})
    assert response.status_code == 404
    assert set(response.get_json()["error"]) == {"code", "message", "details"}


def test_update_category_duplicate_name_conflict(client, db_session, admin):
    first = add_category(db_session, name="Cables")
    second = add_category(db_session, name="Repuestos")
    login(client, admin)
    response = client.patch(f"/api/v1/categories/{second.id}", json={"name": first.name})
    assert response.status_code == 409
    db_session.refresh(second)
    assert second.name == "Repuestos"


@pytest.mark.parametrize("payload", [{}, {"name": ""}, {"name": None}, {"active": "false"}, {"kind": "enser"}, []])
def test_update_category_validates_payload(client, db_session, admin, payload):
    category = add_category(db_session, name="Cables")
    login(client, admin)
    response = client.patch(f"/api/v1/categories/{category.id}", json=payload)
    assert response.status_code == 400
    assert set(response.get_json()["error"]) == {"code", "message", "details"}
    db_session.refresh(category)
    assert category.name == "Cables"
    assert category.active is True


def test_update_category_edits_name_and_soft_deactivates(client, db_session, admin):
    category = add_category(db_session, name="Cables")
    login(client, admin)
    response = client.patch(f"/api/v1/categories/{category.id}", json={"name": "Cableado", "active": False})
    assert response.status_code == 200
    assert response.get_json() == {
        "id": category.id, "name": "Cableado", "kind": "mercancia", "active": False, "fields": []
    }
    db_session.refresh(category)
    assert category.name == "Cableado"
    assert category.active is False
    assert [item["id"] for item in client.get("/api/v1/categories?active=false").get_json()] == [category.id]
