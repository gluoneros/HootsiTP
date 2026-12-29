import pytest

from hootsitp.auth.security import hash_password
from hootsitp.models import Location, User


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


def add_location(db_session, *, name="Bodega Central", area=None, description=None, active=True):
    location = Location(name=name, area=area, description=description, active=active)
    db_session.add(location)
    db_session.commit()
    return location


# CA-1: GET /api/v1/locations


def test_list_locations_requires_session(client, db_session):
    add_location(db_session)
    response = client.get("/api/v1/locations")
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "unauthorized"


@pytest.mark.parametrize("role", ["admin", "operador"])
def test_list_locations_allows_admin_and_operador(client, db_session, role):
    user = add_user(db_session, email=f"{role}@example.com", role=role)
    active = add_location(db_session, name="Activa", active=True)
    add_location(db_session, name="Inactiva", active=False)
    login(client, user)

    response = client.get("/api/v1/locations")
    assert response.status_code == 200
    assert response.get_json() == [
        {
            "id": active.id,
            "name": "Activa",
            "area": None,
            "description": None,
            "active": True,
        }
    ]


def test_list_locations_filters_by_active(client, db_session, admin):
    active = add_location(db_session, name="Activa", active=True)
    inactive = add_location(db_session, name="Inactiva", active=False)
    login(client, admin)

    active_only = client.get("/api/v1/locations?active=true")
    assert active_only.status_code == 200
    assert [item["id"] for item in active_only.get_json()] == [active.id]

    inactive_only = client.get("/api/v1/locations?active=false")
    assert inactive_only.status_code == 200
    assert [item["id"] for item in inactive_only.get_json()] == [inactive.id]

    invalid = client.get("/api/v1/locations?active=maybe")
    assert invalid.status_code == 400
    assert invalid.get_json()["error"]["code"] == "bad_request"


# CA-2: POST /api/v1/locations


def test_create_location_requires_admin(client, db_session, operador):
    assert client.post("/api/v1/locations", json={"name": "Taller"}).status_code == 401

    login(client, operador)
    forbidden = client.post("/api/v1/locations", json={"name": "Taller"})
    assert forbidden.status_code == 403
    assert forbidden.get_json()["error"]["code"] == "forbidden"
    assert db_session.query(Location).count() == 0


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": ""},
        {"name": "   "},
        {"name": 123},
        {"name": "Taller", "area": 123},
        {"name": "Taller", "description": 123},
        {"name": "Taller", "extra": "nope"},
        [],
    ],
)
def test_create_location_validates_payload(client, admin, payload):
    login(client, admin)
    response = client.post("/api/v1/locations", json=payload)
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "bad_request"


def test_create_location_rejects_non_json_body(client, admin):
    login(client, admin)
    response = client.post("/api/v1/locations", data="not json", content_type="text/plain")
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "bad_request"


def test_create_location_success_and_duplicate_conflict(client, db_session, admin):
    login(client, admin)
    response = client.post(
        "/api/v1/locations",
        json={"name": "Bodega Central", "area": "Almacén", "description": "Principal"},
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["name"] == "Bodega Central"
    assert body["area"] == "Almacén"
    assert body["description"] == "Principal"
    assert body["active"] is True
    assert db_session.query(Location).count() == 1

    duplicate = client.post("/api/v1/locations", json={"name": "Bodega Central"})
    assert duplicate.status_code == 409
    assert duplicate.get_json()["error"]["code"] == "conflict"
    assert "details" in duplicate.get_json()["error"]
    assert db_session.query(Location).count() == 1


# CA-3: PATCH /api/v1/locations/<id>


def test_update_location_requires_admin(client, db_session, operador):
    location = add_location(db_session, name="Taller")
    assert client.patch(f"/api/v1/locations/{location.id}", json={"name": "X"}).status_code == 401

    login(client, operador)
    forbidden = client.patch(f"/api/v1/locations/{location.id}", json={"name": "X"})
    assert forbidden.status_code == 403
    db_session.refresh(location)
    assert location.name == "Taller"


def test_update_location_not_found(client, admin):
    login(client, admin)
    response = client.patch("/api/v1/locations/999", json={"name": "Nueva"})
    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "not_found"


def test_update_location_duplicate_name_conflict(client, db_session, admin):
    first = add_location(db_session, name="Bodega Central")
    second = add_location(db_session, name="Taller")
    login(client, admin)

    response = client.patch(f"/api/v1/locations/{second.id}", json={"name": first.name})
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "conflict"
    db_session.refresh(second)
    assert second.name == "Taller"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": ""},
        {"name": "   "},
        {"name": None},
        {"active": "false"},
        {"area": 123},
        {"description": 123},
        {"unknown": "field"},
        [],
    ],
)
def test_update_location_validates_payload(client, db_session, admin, payload):
    location = add_location(db_session, name="Taller", active=True)
    login(client, admin)
    response = client.patch(f"/api/v1/locations/{location.id}", json=payload)
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "bad_request"
    db_session.refresh(location)
    assert location.name == "Taller"
    assert location.active is True


def test_update_location_edits_fields_and_soft_deletes(client, db_session, admin):
    location = add_location(db_session, name="Taller", area="Vieja", description="Vieja")
    login(client, admin)

    response = client.patch(
        f"/api/v1/locations/{location.id}",
        json={
            "name": "Taller Nuevo",
            "area": "Mantenimiento",
            "description": "Actualizada",
            "active": False,
        },
    )
    assert response.status_code == 200
    assert response.get_json() == {
        "id": location.id,
        "name": "Taller Nuevo",
        "area": "Mantenimiento",
        "description": "Actualizada",
        "active": False,
    }
    db_session.refresh(location)
    assert location.name == "Taller Nuevo"
    assert location.area == "Mantenimiento"
    assert location.description == "Actualizada"
    assert location.active is False

    # Soft delete keeps the record accessible when filtering inactive locations.
    listed = client.get("/api/v1/locations?active=false")
    assert [item["id"] for item in listed.get_json()] == [location.id]
    assert client.get("/api/v1/locations").get_json() == []


def test_update_location_allows_clearing_optional_fields(client, db_session, admin):
    location = add_location(db_session, name="Taller", area="Vieja", description="Vieja")
    login(client, admin)

    response = client.patch(
        f"/api/v1/locations/{location.id}",
        json={"area": None, "description": None},
    )
    assert response.status_code == 200
    assert response.get_json()["area"] is None
    assert response.get_json()["description"] is None
