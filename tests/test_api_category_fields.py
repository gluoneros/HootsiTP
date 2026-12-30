import pytest
from sqlalchemy.exc import IntegrityError

from hootsitp.auth.security import hash_password
from hootsitp.models import Category, CategoryField, Item, User


PASSWORD = "correct horse battery staple"


def add_user(db_session, email, role):
    user = User(name=role, email=email, password_hash=hash_password(PASSWORD), role=role, active=True)
    db_session.add(user)
    db_session.commit()
    return user


def login(client, user):
    assert client.post("/api/v1/auth/login", json={"email": user.email, "password": PASSWORD}).status_code == 200


def add_category(db_session, name):
    category = Category(name=name, kind="enser")
    db_session.add(category)
    db_session.commit()
    return category


@pytest.fixture
def admin(db_session):
    return add_user(db_session, "admin-fields@example.com", "admin")


@pytest.fixture
def operador(db_session):
    return add_user(db_session, "operador-fields@example.com", "operador")


def test_create_field_auth_roles_and_missing_category(client, db_session, admin, operador):
    payload = {"key": "ram_gb", "label": "RAM", "type": "number", "required": True}
    assert client.post("/api/v1/categories/1/fields", json=payload).status_code == 401
    login(client, operador)
    response = client.post("/api/v1/categories/1/fields", json=payload)
    assert response.status_code == 403
    assert db_session.query(CategoryField).count() == 0
    login(client, admin)
    assert client.post("/api/v1/categories/999/fields", json=payload).status_code == 404


@pytest.mark.parametrize("field_type", ["text", "number", "date", "boolean", "select"])
def test_create_field_supported_types(client, db_session, admin, field_type):
    category = add_category(db_session, "Category " + field_type)
    login(client, admin)
    payload = {"key": "field_" + field_type, "label": "Field", "type": field_type}
    if field_type == "select":
        payload["options"] = ["a", "b"]
    response = client.post(f"/api/v1/categories/{category.id}/fields", json=payload)
    assert response.status_code == 201
    body = response.get_json()
    assert set(body) == {"id", "key", "label", "type", "required", "options", "active"}
    assert body["type"] == field_type and body["required"] is False and body["active"] is True


@pytest.mark.parametrize("payload", [
    {}, {"key": "Upper", "label": "x", "type": "text"},
    {"key": "x" * 81, "label": "x", "type": "text"},
    {"key": "valid", "label": "  ", "type": "text"},
    {"key": "valid", "label": "x" * 121, "type": "text"},
    {"key": "valid", "label": "x", "type": "bad"},
    {"key": "valid", "label": "x", "type": "text", "required": 1},
    {"key": "valid", "label": "x", "type": "select"},
    {"key": "valid", "label": "x", "type": "select", "options": []},
    {"key": "valid", "label": "x", "type": "select", "options": ["a", "a"]},
    {"key": "valid", "label": "x", "type": "text", "options": ["a"]},
    {"key": "valid", "label": "x", "type": "text", "unknown": 1},
])
def test_create_field_rejects_invalid_payload_with_field_details(client, db_session, admin, payload):
    category = add_category(db_session, "Validation")
    login(client, admin)
    response = client.post(f"/api/v1/categories/{category.id}/fields", json=payload)
    assert response.status_code == 400
    assert response.get_json()["error"]["details"].get("field")


def test_field_key_unique_per_category_and_conflict(client, db_session, admin):
    first = add_category(db_session, "First")
    second = add_category(db_session, "Second")
    login(client, admin)
    payload = {"key": "color", "label": "Color", "type": "text"}
    assert client.post(f"/api/v1/categories/{first.id}/fields", json=payload).status_code == 201
    assert client.post(f"/api/v1/categories/{second.id}/fields", json=payload).status_code == 201
    response = client.post(f"/api/v1/categories/{first.id}/fields", json=payload)
    assert response.status_code == 409
    assert db_session.query(CategoryField).count() == 2


def test_field_integrity_error_is_conflict(client, db_session, admin, monkeypatch):
    category = add_category(db_session, "Concurrent")
    login(client, admin)

    def fail_commit():
        raise IntegrityError("unique category field key", {}, Exception("duplicate"))

    monkeypatch.setattr(db_session, "commit", fail_commit)
    response = client.post(f"/api/v1/categories/{category.id}/fields", json={"key": "serial", "label": "Serial", "type": "text"})
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "conflict"


def test_patch_field_permissions_ownership_validation_and_soft_deactivation(client, db_session, admin, operador):
    first, second = add_category(db_session, "Patch first"), add_category(db_session, "Patch second")
    field = CategoryField(category_id=first.id, key="serial", label="Serial", type="text", required=False, options=None)
    db_session.add(field)
    db_session.commit()
    item = Item(category_id=first.id, name="Laptop", attributes={"serial": "ABC-123"})
    db_session.add(item)
    db_session.commit()
    assert client.patch(f"/api/v1/categories/{first.id}/fields/{field.id}", json={"active": False}).status_code == 401
    login(client, operador)
    assert client.patch(f"/api/v1/categories/{first.id}/fields/{field.id}", json={"active": False}).status_code == 403
    login(client, admin)
    assert client.patch("/api/v1/categories/999/fields/999", json={"active": False}).status_code == 404
    assert client.patch(f"/api/v1/categories/{second.id}/fields/{field.id}", json={"active": False}).status_code == 404
    for invalid in [{}, {"key": "changed"}, {"type": "number"}, {"category_id": second.id}, {"unknown": 1}, {"active": "false"}]:
        assert client.patch(f"/api/v1/categories/{first.id}/fields/{field.id}", json=invalid).status_code == 400
    response = client.patch(f"/api/v1/categories/{first.id}/fields/{field.id}", json={"label": "Asset serial", "active": False})
    assert response.status_code == 200
    db_session.expire_all()
    saved = db_session.get(CategoryField, field.id)
    assert saved is not None and saved.active is False and saved.label == "Asset serial"
    assert db_session.get(Item, item.id).attributes == {"serial": "ABC-123"}
    listed = client.get("/api/v1/categories").get_json()
    assert listed[0]["fields"][0]["active"] is False


def test_select_options_patch_validation(client, db_session, admin):
    category = add_category(db_session, "Select")
    field = CategoryField(category_id=category.id, key="shade", label="Shade", type="select", required=False, options=["red"])
    db_session.add(field)
    db_session.commit()
    login(client, admin)
    for options in [None, [], [""], ["red", "red"], [1]]:
        assert client.patch(f"/api/v1/categories/{category.id}/fields/{field.id}", json={"options": options}).status_code == 400
    assert client.patch(f"/api/v1/categories/{category.id}/fields/{field.id}", json={"options": ["blue"]}).status_code == 200


def test_list_categories_includes_inactive_fields(client, db_session, admin):
    category = add_category(db_session, "All fields")
    db_session.add(CategoryField(category_id=category.id, key="old", label="Old", type="text", active=False))
    db_session.commit()
    login(client, admin)
    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    assert response.get_json()[0]["fields"][0]["active"] is False
