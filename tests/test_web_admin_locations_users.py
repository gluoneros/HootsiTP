import logging

import pytest
from sqlalchemy.exc import IntegrityError

from hootsitp.auth.security import hash_password
from hootsitp.models import Category, Item, Location, Movement, User

PASSWORD = "correct horse battery staple"


def add_user(db_session, role):
    user = User(name=role, email=f"{role}-web-loc-users@example.com", password_hash=hash_password(PASSWORD),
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
    inactive_location = Location(name="Depósito viejo", active=False)
    inactive_user = User(name="Baja", email="baja-web-loc-users@example.com",
                         password_hash=hash_password(PASSWORD), role="operador", active=False)
    db_session.add_all([inactive_location, inactive_user])
    db_session.commit()

    assert client.get("/admin/locations").status_code == 302
    assert client.get("/admin/locations").headers["Location"].endswith("/login")
    assert client.get("/admin/users").status_code == 302
    assert client.get("/admin/users").headers["Location"].endswith("/login")

    login(client, operator)
    assert client.get("/admin/locations").status_code == 403  # ESC-002 web
    assert client.get("/admin/users").status_code == 403
    for path, data in [("/admin/locations", {"name": "Nope"}),
                       (f"/admin/locations/{inactive_location.id}", {"name": "Nope", "active": "true"}),
                       ("/admin/users", {"name": "Nope", "email": "nuevo@example.com",
                                         "password": "password123", "role": "admin"}),
                       (f"/admin/users/{inactive_user.id}", {"name": "Nope", "role": "admin", "active": "true"})]:
        assert client.post(path, data=data).status_code == 403
    db_session.expire_all()
    assert Location.query.count() == 1 and User.query.count() == 3

    login(client, admin)
    response = client.get("/admin/locations")
    assert response.status_code == 200 and "Depósito viejo" in response.data.decode() and b"inactiva" in response.data
    response = client.get("/admin/users")
    assert response.status_code == 200 and b"Baja" in response.data and b"inactivo" in response.data


def test_ca2_locations_create_edit_soft_deactivate_and_visible_errors(client, db_session, users, monkeypatch):
    admin, _ = users
    login(client, admin)
    for data in [{"name": "  ", "area": "x", "description": ""},
                 {"name": "X" * 121, "area": "x", "description": ""},
                 {"name": "Ok", "area": "A" * 121, "description": ""},
                 {"name": "Ok", "area": "x", "extra": "no"}]:
        response = client.post("/admin/locations", data=data)
        assert response.status_code == 400 and b'role="alert"' in response.data
    assert Location.query.count() == 0

    response = client.post("/admin/locations", data={"name": "  Galpón  ", "area": "  Norte ", "description": " Principal "})
    assert response.status_code == 303
    location = Location.query.one()
    assert location.name == "Galpón" and location.area == "Norte" and location.description == " Principal "
    assert location.active is True

    response = client.post("/admin/locations", data={"name": "Galpón", "area": "", "description": ""})
    assert response.status_code == 409 and b"Ya existe" in response.data
    assert 'value="Galpón"' in response.data.decode()  # lo introducido no se pierde
    assert Location.query.count() == 1

    def duplicate_commit():
        raise IntegrityError("duplicate location", {}, Exception("duplicate"))
    monkeypatch.setattr(db_session, "commit", duplicate_commit)
    response = client.post("/admin/locations", data={"name": "Racing", "area": "", "description": ""})
    assert response.status_code == 409 and b"Ya existe" in response.data and b"Racing" in response.data
    db_session.rollback()
    monkeypatch.undo()

    assert client.post(f"/admin/locations/{location.id}", data={
        "name": "Galpón 2", "area": "Sur", "description": "Editada", "active": "false"}).status_code == 303
    db_session.expire_all()
    saved = db_session.get(Location, location.id)
    assert (saved.name, saved.area, saved.description) == ("Galpón 2", "Sur", "Editada")
    assert saved.active is False and Location.query.count() == 1  # baja lógica, sin borrado físico

    other = Location(name="Otra")
    db_session.add(other)
    db_session.commit()
    response = client.post(f"/admin/locations/{location.id}",
                           data={"name": "Otra", "area": "", "description": "", "active": "true"})
    assert response.status_code == 409 and b"Ya existe" in response.data and b"Otra" in response.data
    response = client.post(f"/admin/locations/{location.id}",
                           data={"name": "Galpón 2", "area": "", "description": "", "active": "quizas"})
    assert response.status_code == 400 and b'role="alert"' in response.data


def test_ca3_users_create_edit_soft_deactivate_and_visible_errors(client, db_session, users, monkeypatch):
    admin, _ = users
    login(client, admin)
    for data in [{"name": " ", "email": "a@b.co", "password": "password123", "role": "operador"},
                 {"name": "Ana", "email": "", "password": "password123", "role": "operador"},
                 {"name": "Ana", "email": "ana@example.com", "password": "corta", "role": "operador"},
                 {"name": "Ana", "email": "ana@example.com", "password": "password123", "role": "root"},
                 {"name": "Ana", "email": "ana@example.com", "password": "password123", "role": "operador",
                  "active": "true"}]:
        response = client.post("/admin/users", data=data)
        assert response.status_code == 400 and b'role="alert"' in response.data
    assert User.query.count() == 2

    response = client.post("/admin/users", data={"name": " Ana ", "email": " ana@example.com ",
                                                 "password": "password123", "role": "operador"})
    assert response.status_code == 303
    user = User.query.filter_by(email="ana@example.com").one()
    assert user.name == "Ana" and user.role == "operador" and user.active is True
    assert user.password_hash != "password123" and user.password_hash.startswith("$2")

    response = client.post("/admin/users", data={"name": "Otra", "email": "ana@example.com",
                                                 "password": "password123", "role": "operador"})
    assert response.status_code == 409 and b"Ya existe" in response.data
    assert b"ana@example.com" in response.data
    assert User.query.count() == 3

    def duplicate_commit():
        raise IntegrityError("duplicate email", {}, Exception("duplicate"))
    monkeypatch.setattr(db_session, "commit", duplicate_commit)
    response = client.post("/admin/users", data={"name": "Racing", "email": "racing@example.com",
                                                 "password": "password123", "role": "operador"})
    assert response.status_code == 409 and b"Ya existe" in response.data
    db_session.rollback()
    monkeypatch.undo()

    original_hash = user.password_hash
    for data in [{"name": "Ana", "role": "admin", "active": "true", "email": "otro@example.com"},
                 {"name": "Ana", "role": "admin", "active": "true", "password": "password123"}]:
        response = client.post(f"/admin/users/{user.id}", data=data)
        assert response.status_code == 400 and b'role="alert"' in response.data
    assert client.post(f"/admin/users/{user.id}", data={"name": "Ana", "role": "jefe",
                                                        "active": "true"}).status_code == 400
    assert client.post(f"/admin/users/{user.id}", data={"name": "Ana", "role": "admin",
                                                        "active": "false"}).status_code == 303
    db_session.expire_all()
    saved = db_session.get(User, user.id)
    assert saved.name == "Ana" and saved.role == "admin" and saved.active is False
    assert saved.email == "ana@example.com" and saved.password_hash == original_hash
    assert User.query.count() == 3  # baja lógica, sin borrado físico

    response = client.post(f"/admin/users/{user.id}", data={"name": "Ana", "role": "admin", "active": "true",
                                                             "extra": "x"})
    assert response.status_code == 400 and b'role="alert"' in response.data


def test_ca4_hashes_never_exposed_invalid_roles_rejected_and_soft_deletes_keep_history(
        client, db_session, users, caplog):
    admin, operador = users
    location = Location(name="Andén 1")
    db_session.add(location)
    db_session.flush()
    category_row = Category(name="Mercadería", kind="mercancia")
    db_session.add(category_row)
    db_session.flush()
    item = Item(category_id=category_row.id, location_id=location.id, responsible_id=operador.id,
                name="Laptop", price=0)
    db_session.add(item)
    db_session.flush()
    movement = Movement(item_id=item.id, user_id=operador.id, location_id=location.id,
                        type="in", quantity=1)
    db_session.add(movement)
    db_session.commit()

    login(client, admin)
    caplog.set_level(logging.DEBUG)
    response = client.post("/admin/users", data={"name": "Nuevo", "email": "nuevo@example.com",
                                                 "password": "password123", "role": "operador"})
    assert response.status_code == 303
    assert client.post("/admin/locations", data={"name": "Andén 2", "area": "", "description": ""}).status_code == 303
    client.post("/admin/users", data={"name": "Bad", "email": "", "password": "corta", "role": "root"})
    for path in ("/admin/users", "/admin/locations"):
        assert b"password_hash" not in client.get(path).data
        assert b"$2" not in client.get(path).data
    db_session.expire_all()
    created = User.query.filter_by(email="nuevo@example.com").one()
    assert created.password_hash not in client.get("/admin/users").data.decode()
    assert "$2" not in caplog.text and "password123" not in caplog.text

    # Roles inválidos se rechazan sin tocar la base.
    assert client.post("/admin/users", data={"name": "X", "email": "x@x.co",
                                             "password": "password123", "role": "root"}).status_code == 400
    assert client.post(f"/admin/users/{created.id}", data={"name": "X", "role": "root",
                                                           "active": "true"}).status_code == 400

    # Baja lógica de ubicación y usuario conservan ítems, movimientos e historial.
    assert client.post(f"/admin/locations/{location.id}", data={"name": "Andén 1", "area": "",
                                                                "description": "", "active": "false"}).status_code == 303
    assert client.post(f"/admin/users/{operador.id}", data={"name": "Operador", "role": "operador",
                                                            "active": "false"}).status_code == 303
    db_session.expire_all()
    assert db_session.get(Location, location.id).active is False
    assert db_session.get(User, operador.id).active is False
    assert db_session.get(Item, item.id).location_id == location.id
    assert db_session.get(Movement, movement.id).location_id == location.id
    assert Movement.query.count() == 1

    # Pantallas extienden base.html (nav y layout compartidos).
    for path in ("/admin/locations", "/admin/users"):
        data = client.get(path).data.decode()
        assert b'class="site-header"' in client.get(path).data
        assert "Cerrar" in data and "<main" in data
