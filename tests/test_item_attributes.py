from datetime import date

import pytest

from hootsitp.models import Category, CategoryField
from hootsitp.services.attributes import AttributeValidationError, validate_field_value, validate_item_attributes


def field(kind, required=False, options=None, active=True, key="value"):
    return CategoryField(key=key, label=key, type=kind, required=required, options=options, active=active)


@pytest.mark.parametrize(("kind", "value", "expected"), [
    ("text", "hello", "hello"), ("number", 1, 1), ("number", 1.5, 1.5),
    ("date", "2024-02-29", "2024-02-29"), ("boolean", False, False),
    ("select", "a", "a"),
])
def test_validate_field_value_accepts_types(kind, value, expected):
    assert validate_field_value(field(kind, options=["a"]), value) == expected


@pytest.mark.parametrize(("kind", "value"), [
    ("text", "  "), ("number", True), ("number", float("inf")),
    ("date", "2023-02-29"), ("date", "2024-2-1"), ("boolean", 1), ("select", "b"),
])
def test_validate_field_value_rejects_invalid_values(kind, value):
    with pytest.raises(AttributeValidationError):
        validate_field_value(field(kind, required=True, options=["a"]), value)


def test_required_optional_and_null_values():
    category = Category(name="Laptops", kind="enser")
    category.fields = [field("number", required=True, key="ram_gb"), field("text", key="note")]
    with pytest.raises(AttributeValidationError) as error:
        validate_item_attributes(category, {})
    assert error.value.field == "ram_gb"
    assert validate_item_attributes(category, {"ram_gb": 16, "note": None}) == {"ram_gb": 16, "note": None}


def test_inactive_and_legacy_attributes_are_preserved_and_not_writable():
    category = Category(name="Laptops", kind="enser")
    category.fields = [field("number", required=True, key="ram_gb"), field("text", active=False, key="old")]
    assert validate_item_attributes(category, {"ram_gb": 16, "color": "azul"}) == {"ram_gb": 16, "color": "azul"}
    with pytest.raises(AttributeValidationError) as error:
        validate_item_attributes(category, {"old": "x"})
    assert error.value.field == "old"
    assert validate_item_attributes(category, {"ram_gb": 32}, existing={"ram_gb": 16, "old": "legacy"}) == {"ram_gb": 32, "old": "legacy"}


def test_api_create_and_patch_validate_dynamic_attributes_and_preserve_inactive(client, db_session):
    from hootsitp.auth.security import hash_password
    from hootsitp.models import Item, User

    user = User(name="Admin", email="attributes@example.com", password_hash=hash_password("correct horse battery staple"), role="admin")
    category = Category(name="API Laptops", kind="enser")
    category.fields = [field("number", required=True, key="ram_gb"), field("text", key="note")]
    db_session.add_all([user, category])
    db_session.commit()
    client.post("/api/v1/auth/login", json={"email": user.email, "password": "correct horse battery staple"})

    count_before = db_session.query(Item).count()
    missing = client.post("/api/v1/items", json={"name": "Laptop", "category_id": category.id})
    assert missing.status_code == 400
    assert db_session.query(Item).count() == count_before
    assert missing.get_json()["error"]["details"] == {"field": "ram_gb"}
    bad = client.post("/api/v1/items", json={"name": "Laptop", "category_id": category.id, "attributes": {"ram_gb": True}})
    assert bad.status_code == 400
    created = client.post("/api/v1/items", json={"name": "Laptop", "category_id": category.id, "attributes": {"ram_gb": 16, "color": "azul"}})
    assert created.status_code == 201
    item_id = created.get_json()["id"]

    historical = db_session.get(Item, item_id)
    inactive = category.fields[0]
    inactive.active = False
    historical.attributes = {"ram_gb": 16, "legacy_old": "keep"}
    db_session.commit()
    updated = client.patch(f"/api/v1/items/{item_id}", json={"attributes": {"color": "rojo"}})
    assert updated.status_code == 200
    assert updated.get_json()["attributes"] == {"ram_gb": 16, "legacy_old": "keep", "color": "rojo"}
    assert client.get(f"/api/v1/items/{item_id}").get_json()["attributes"]["ram_gb"] == 16
    assert client.get("/api/v1/items").get_json()["items"][0]["attributes"]["ram_gb"] == 16
    conflict = client.patch(f"/api/v1/items/{item_id}", json={"attributes": {"ram_gb": 32}})
    assert conflict.status_code == 400
    assert conflict.get_json()["error"]["details"] == {"field": "ram_gb"}


def test_api_optional_only_category_accepts_partial_and_omitted_attributes(client, db_session):
    from hootsitp.auth.security import hash_password
    from hootsitp.models import User

    user = User(name="Admin", email="optional@example.com", password_hash=hash_password("correct horse battery staple"), role="admin")
    category = Category(name="Optional", kind="mercancia")
    category.fields = [field("text", key="note")]
    db_session.add_all([user, category])
    db_session.commit()
    client.post("/api/v1/auth/login", json={"email": user.email, "password": "correct horse battery staple"})
    response = client.post("/api/v1/items", json={"name": "Item", "category_id": category.id})
    assert response.status_code == 201
    assert response.get_json()["attributes"] == {}
    null_value = client.post("/api/v1/items", json={"name": "Item 2", "category_id": category.id, "attributes": {"note": None}})
    assert null_value.status_code == 201
    assert null_value.get_json()["attributes"] == {"note": None}
