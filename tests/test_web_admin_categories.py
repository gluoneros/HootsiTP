import pytest
from sqlalchemy.exc import IntegrityError

from hootsitp.auth.security import hash_password
from hootsitp.models import Category, CategoryField, Item, User


PASSWORD = "correct horse battery staple"


def add_user(db_session, role):
    user = User(name=role, email=f"{role}-web-categories@example.com", password_hash=hash_password(PASSWORD),
                role=role, active=True)
    db_session.add(user)
    db_session.commit()
    return user


def login(client, user):
    assert client.post("/api/v1/auth/login", json={"email": user.email, "password": PASSWORD}).status_code == 200


@pytest.fixture
def users(db_session):
    return add_user(db_session, "admin"), add_user(db_session, "operador")


def test_ca1_auth_admin_lists_all_and_operator_cannot_mutate(client, db_session, users):
    admin, operator = users
    category = Category(name="Inactiva", kind="enser", active=False)
    db_session.add(category)
    db_session.flush()
    field = CategoryField(category_id=category.id, key="old_field", label="Old", type="text", active=False)
    db_session.add(field)
    db_session.commit()

    response = client.get("/admin/categories")
    assert response.status_code == 302 and response.headers["Location"].endswith("/login")
    login(client, operator)
    assert client.get("/admin/categories").status_code == 403
    paths = ["/admin/categories", f"/admin/categories/{category.id}",
             f"/admin/categories/{category.id}/fields", f"/admin/categories/{category.id}/fields/{field.id}"]
    for path in paths:
        assert client.post(path, data={"name": "Nope", "kind": "enser"}).status_code == 403
    db_session.expire_all()
    assert Category.query.count() == 1 and CategoryField.query.count() == 1

    login(client, admin)
    response = client.get("/admin/categories")
    assert response.status_code == 200
    assert b"Inactiva" in response.data and b"old_field" in response.data and b"Old" in response.data
    assert b"Guardar categor" in response.data and b"Agregar campo" in response.data


def test_ca2_category_create_edit_soft_deactivate_and_visible_validation(client, db_session, users, monkeypatch):
    admin, _ = users
    login(client, admin)
    for data in [{"name": "  ", "kind": "enser"}, {"name": "X" * 121, "kind": "enser"},
                 {"name": "Nombre", "kind": "bad"}, {"name": "Nombre", "kind": "enser", "extra": "x"}]:
        response = client.post("/admin/categories", data=data)
        assert response.status_code == 400 and b"role=\"alert\"" in response.data
    response = client.post("/admin/categories", data={"name": "  Laptops ", "kind": "enser"})
    assert response.status_code == 303
    category = Category.query.one()
    assert category.name == "Laptops" and category.kind == "enser"
    response = client.post("/admin/categories", data={"name": "Laptops", "kind": "mercancia"})
    assert response.status_code == 409 and b"Ya existe" in response.data
    assert Category.query.count() == 1

    assert client.post(f"/admin/categories/{category.id}", data={"name": "Laptop", "active": "false"}).status_code == 303
    db_session.expire_all()
    assert db_session.get(Category, category.id).name == "Laptop" and not db_session.get(Category, category.id).active

    second = Category(name="Second", kind="mercancia")
    db_session.add(second)
    db_session.commit()
    response = client.post(f"/admin/categories/{category.id}", data={"name": "Second", "active": "true"})
    assert response.status_code == 409 and b"Second" in response.data

    def duplicate_commit():
        raise IntegrityError("duplicate category", {}, Exception("duplicate"))
    monkeypatch.setattr(db_session, "commit", duplicate_commit)
    response = client.post("/admin/categories", data={"name": "Racing", "kind": "enser"})
    assert response.status_code == 409 and b"Racing" in response.data
    db_session.rollback()


def test_ca3_create_field_reuses_t4_validation_normalizes_options_and_preserves_errors(client, db_session, users, monkeypatch):
    admin, _ = users
    category = Category(name="Devices", kind="enser")
    db_session.add(category)
    db_session.commit()
    login(client, admin)
    invalid = [
        {"key": "Bad", "label": "x", "type": "text", "required": "false"},
        {"key": "valid", "label": " ", "type": "text", "required": "false"},
        {"key": "valid", "label": "x", "type": "unknown", "required": "false"},
        {"key": "valid", "label": "x", "type": "text", "required": "false", "extra": "no"},
    ]
    for data in invalid:
        response = client.post(f"/admin/categories/{category.id}/fields", data=data)
        assert response.status_code == 400 and b"role=\"alert\"" in response.data
    response = client.post(f"/admin/categories/{category.id}/fields", data={
        "key": "ram_gb", "label": "RAM", "type": "number", "required": "true", "options": "ignored",
    })
    assert response.status_code == 400 and b"ram_gb" in response.data and b"RAM" in response.data
    assert CategoryField.query.count() == 0

    response = client.post(f"/admin/categories/{category.id}/fields", data={
        "key": "shade", "label": "Shade", "type": "select", "required": "false",
        "options": " red \n\nblue\nred\n",
    })
    assert response.status_code == 303
    field = CategoryField.query.one()
    assert field.options == ["red", "blue"]
    response = client.post(f"/admin/categories/{category.id}/fields", data={
        "key": "ram_gb", "label": "RAM", "type": "number", "required": "true", "options": "",
    })
    assert response.status_code == 303
    new_item_form = client.get(f"/items/new?category_id={category.id}")
    assert new_item_form.status_code == 200 and b'name="attribute:ram_gb"' in new_item_form.data
    for value in ["", "not-a-number"]:
        response = client.post("/items/new", data={"category_id": str(category.id), "name": "Laptop",
                                                    "price": "0", "attribute:ram_gb": value})
        assert response.status_code == 400 and b"RAM" in response.data
    response = client.post("/items/new", data={"category_id": str(category.id), "name": "Laptop",
                                                "price": "0", "attribute:ram_gb": "16"})
    assert response.status_code == 303
    response = client.post(f"/admin/categories/{category.id}/fields", data={
        "key": "shade", "label": "Duplicate", "type": "text", "required": "false",
    })
    assert response.status_code == 409 and b"Duplicate" in response.data
    assert CategoryField.query.count() == 2

    def duplicate_commit():
        raise IntegrityError("duplicate field", {}, Exception("duplicate"))
    monkeypatch.setattr(db_session, "commit", duplicate_commit)
    response = client.post(f"/admin/categories/{category.id}/fields", data={
        "key": "new_field", "label": "Entered label", "type": "text", "required": "false",
    })
    assert response.status_code == 409 and b"Entered label" in response.data
    db_session.rollback()


def test_ca4_field_edit_immutable_key_type_404_and_esc004(client, db_session, users):
    admin, _ = users
    category = Category(name="Assets", kind="enser")
    db_session.add(category)
    db_session.flush()
    field = CategoryField(category_id=category.id, key="ram_gb", label="RAM", type="number", required=True)
    db_session.add(field)
    item = Item(category_id=category.id, name="Laptop", attributes={"ram_gb": 16})
    db_session.add(item)
    db_session.commit()
    login(client, admin)

    for payload in [{"label": "x", "required": "true", "active": "true", "key": "different"},
                    {"label": "x", "required": "true", "active": "true", "type": "text"}]:
        response = client.post(f"/admin/categories/{category.id}/fields/{field.id}", data=payload)
        assert response.status_code == 400
    other = Category(name="Other", kind="enser")
    db_session.add(other)
    db_session.commit()
    assert client.post(f"/admin/categories/{other.id}/fields/{field.id}", data={"label": "x", "required": "false", "active": "false"}).status_code == 404
    assert client.post(f"/admin/categories/{category.id}/fields/999", data={"label": "x", "required": "false", "active": "false"}).status_code == 404

    response = client.post(f"/admin/categories/{category.id}/fields/{field.id}", data={
        "label": "Memory", "required": "false", "active": "false",
    })
    assert response.status_code == 303
    db_session.expire_all()
    saved = db_session.get(CategoryField, field.id)
    assert saved.key == "ram_gb" and saved.type == "number" and not saved.active
    assert db_session.get(Item, item.id).attributes == {"ram_gb": 16}
    assert b"ram_gb" not in client.get(f"/items/new?category_id={category.id}").data
    detail = client.get(f"/items/{item.id}")
    assert detail.status_code == 200 and b"Memory" in detail.data and b"16" in detail.data
