from hootsitp.auth.security import hash_password, verify_password
from hootsitp.models import User


def add_user(db_session, *, name="Admin User", email="admin@example.com", role="admin"):
    user = User(
        name=name,
        email=email,
        password_hash=hash_password("administrator-password"),
        role=role,
        active=True,
    )
    db_session.add(user)
    db_session.commit()
    return user


def login(client, user):
    return client.post(
        "/api/v1/auth/login",
        json={"email": user.email, "password": "administrator-password"},
    )


def test_users_endpoints_require_admin_and_do_not_mutate_for_operator(client, db_session):
    operator = add_user(db_session, name="Operator", email="operator@example.com", role="operador")
    before_count = User.query.count()

    for response in (
        client.get("/api/v1/users"),
        client.post("/api/v1/users", json={"name": "New", "email": "new@example.com", "password": "password8", "role": "operador"}),
        client.patch(f"/api/v1/users/{operator.id}", json={"name": "Changed"}),
    ):
        assert response.status_code == 401
        assert set(response.get_json()["error"]) == {"code", "message", "details"}

    login(client, operator)
    assert client.get("/api/v1/users").status_code == 403
    assert client.post("/api/v1/users", json={"name": "New", "email": "new@example.com", "password": "password8", "role": "operador"}).status_code == 403
    assert client.patch(f"/api/v1/users/{operator.id}", json={"name": "Changed"}).status_code == 403
    assert User.query.count() == before_count
    db_session.refresh(operator)
    assert operator.name == "Operator"
    assert User.query.filter_by(email="new@example.com").first() is None


def test_admin_creates_user_with_bcrypt_hash_and_duplicate_email_conflicts(client, db_session, app):
    admin = add_user(db_session)
    login(client, admin)
    app.config["BCRYPT_LOG_ROUNDS"] = 4
    payload = {"name": "New User", "email": "new@example.com", "password": "password8", "role": "operador"}

    response = client.post("/api/v1/users", json=payload)
    assert response.status_code == 201
    assert response.get_json() == {"id": response.get_json()["id"], "name": "New User", "email": "new@example.com", "role": "operador", "active": True}
    assert "password_hash" not in response.get_data(as_text=True)
    created = User.query.filter_by(email="new@example.com").one()
    assert verify_password("password8", created.password_hash)
    assert created.password_hash != "password8"

    duplicate = client.post("/api/v1/users", json=payload)
    assert duplicate.status_code == 409
    assert duplicate.get_json()["error"]["code"] == "email_exists"
    assert User.query.filter_by(email="new@example.com").count() == 1


def test_create_user_validates_required_fields_and_password(client, db_session):
    admin = add_user(db_session)
    login(client, admin)
    invalid_payloads = [
        ({"email": "new@example.com", "password": "password8", "role": "operador"}, "name"),
        ({"name": "New", "password": "password8", "role": "operador"}, "email"),
        ({"name": "New", "email": "new@example.com", "password": "", "role": "operador"}, "password"),
        ({"name": "New", "email": "new@example.com", "password": "short", "role": "operador"}, "password"),
        ({"name": "New", "email": "new@example.com", "password": "password8", "role": "invalid"}, "role"),
        ({"name": "New", "email": "new@example.com", "password": "password8", "role": []}, "role"),
    ]
    for payload, field in invalid_payloads:
        response = client.post("/api/v1/users", json=payload)
        assert response.status_code == 400
        assert response.get_json()["error"]["details"]["field"] == field
    assert User.query.count() == 1


def test_list_users_excludes_password_hash(client, db_session):
    admin = add_user(db_session)
    login(client, admin)
    response = client.get("/api/v1/users")
    assert response.status_code == 200
    assert response.get_json() == [{"id": admin.id, "name": admin.name, "email": admin.email, "role": "admin", "active": True}]
    assert "password_hash" not in response.get_data(as_text=True)


def test_patch_user_updates_fields_validates_and_returns_404(client, db_session):
    admin = add_user(db_session)
    target = add_user(db_session, name="Old Name", email="target@example.com", role="operador")
    login(client, admin)

    response = client.patch(f"/api/v1/users/{target.id}", json={"name": "Updated", "role": "admin", "active": False})
    assert response.status_code == 200
    assert response.get_json() == {"id": target.id, "name": "Updated", "email": target.email, "role": "admin", "active": False}
    assert "password_hash" not in response.get_data(as_text=True)
    db_session.refresh(target)
    assert (target.name, target.role, target.active) == ("Updated", "admin", False)

    for payload in ({"role": "invalid"}, {"role": []}, {"active": "false"}, {"name": " "}, {"email": "changed@example.com"}):
        response = client.patch(f"/api/v1/users/{target.id}", json=payload)
        assert response.status_code == 400
    missing = client.patch("/api/v1/users/9999", json={"name": "Missing"})
    assert missing.status_code == 404
    assert missing.get_json()["error"]["code"] == "not_found"
