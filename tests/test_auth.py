import importlib.machinery
from types import SimpleNamespace

from flask import Blueprint, jsonify

from hootsitp import create_app, db
from hootsitp.auth.decorators import get_current_user, login_required, roles_required
from hootsitp.auth.security import hash_password, verify_password
from hootsitp.models import User


def add_user(db_session, *, email="person@example.com", active=True, role="operador"):
    user = User(
        name="Example Person",
        email=email,
        password_hash=hash_password("correct horse battery staple"),
        role=role,
        active=active,
    )
    db_session.add(user)
    db_session.commit()
    return user


def test_bcrypt_hash_uses_configured_cost_and_verifies(app):
    app.config["BCRYPT_LOG_ROUNDS"] = 4
    with app.app_context():
        hashed = hash_password("secret")
        assert hashed.startswith("$2")
        assert verify_password("secret", hashed)
        assert not verify_password("wrong", hashed)
        assert not verify_password("secret", "not-a-bcrypt-hash")


def test_api_login_valid_invalid_inactive_and_no_hash(client, db_session):
    active = add_user(db_session)
    inactive = add_user(db_session, email="inactive@example.com", active=False)

    for payload in (
        {"email": active.email, "password": "wrong"},
        {"email": "missing@example.com", "password": "correct horse battery staple"},
        {"email": inactive.email, "password": "correct horse battery staple"},
        {},
        [],
    ):
        response = client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 401
        assert response.get_json()["error"]["code"] == "invalid_credentials"
        assert "password_hash" not in response.get_data(as_text=True)

    response = client.post(
        "/api/v1/auth/login",
        json={"email": active.email, "password": "correct horse battery staple"},
    )
    assert response.status_code == 200
    assert response.get_json() == {
        "id": active.id,
        "name": active.name,
        "email": active.email,
        "role": active.role,
    }
    assert "password_hash" not in response.get_data(as_text=True)
    assert client.get_cookie("session") is not None


def test_api_logout_requires_session_and_clears_it(client, db_session):
    user = add_user(db_session)
    response = client.post("/api/v1/auth/logout")
    assert response.status_code == 401
    client.post("/api/v1/auth/login", json={"email": user.email, "password": "correct horse battery staple"})
    response = client.post("/api/v1/auth/logout")
    assert response.status_code == 200
    assert response.get_json() == {"message": "Logged out"}
    assert client.post("/api/v1/auth/logout").status_code == 401


def test_decorators_return_api_401_403_and_web_redirect(app, client, db_session):
    @app.get("/api/protected")
    @login_required
    def api_protected():
        return jsonify({"ok": True})

    @app.get("/api/admin-only")
    @roles_required("admin")
    def admin_only():
        return jsonify({"ok": True})

    @app.get("/protected")
    @login_required
    def web_protected():
        return "ok"

    assert client.get("/protected").status_code == 302
    assert client.get("/protected").headers["Location"].endswith("/login")
    assert client.get("/api/protected").status_code == 401
    assert client.get("/api/admin-only").status_code == 401

    user = add_user(db_session)
    client.post("/api/v1/auth/login", json={"email": user.email, "password": "correct horse battery staple"})
    assert client.get("/api/protected").status_code == 200
    forbidden = client.get("/api/admin-only")
    assert forbidden.status_code == 403
    assert forbidden.get_json()["error"]["code"] == "forbidden"


def test_web_login_form_messages_and_shared_session(client, db_session):
    user = add_user(db_session, role="admin")
    page = client.get("/login")
    assert page.status_code == 200
    assert b'name="email"' in page.data
    assert b'name="password"' in page.data
    assert client.post("/login", data={"email": user.email, "password": "bad"}).status_code == 200
    assert "inválidos" in client.post("/login", data={"email": user.email, "password": "bad"}).get_data(as_text=True)
    assert client.post("/login", data={"email": user.email, "password": "correct horse battery staple"}).status_code == 302

    with client.application.test_request_context():
        # The endpoint uses the same Flask session cookie as the API.
        pass
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.post("/logout").status_code == 302


def test_api_blueprint_auto_registers_existing_modules(monkeypatch):
    import hootsitp.api as api

    extra = Blueprint("test_optional_users", __name__)
    extra.get("/users")(lambda: "users")
    module = SimpleNamespace(bp=extra)
    original_find_spec = api.importlib.util.find_spec
    original_import_module = api.importlib.import_module

    def find_spec(name, *args, **kwargs):
        if name == "hootsitp.api.users":
            return importlib.machinery.ModuleSpec(name, loader=None)
        return None

    def import_module(name, package=None):
        if name == ".users" and package == "hootsitp.api":
            return module
        return original_import_module(name, package)

    monkeypatch.setattr(api.importlib.util, "find_spec", find_spec)
    monkeypatch.setattr(api.importlib, "import_module", import_module)
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "SECRET_KEY": "test"})
    assert "/api/v1/users" in {rule.rule for rule in app.url_map.iter_rules()}
    monkeypatch.setattr(api.importlib.util, "find_spec", original_find_spec)
    monkeypatch.setattr(api.importlib, "import_module", original_import_module)


def test_login_template_layout_is_fluid_at_mobile_width(client):
    response = client.get("/login")
    html = response.get_data(as_text=True)
    assert "max-width: 26rem" in html
    assert "width: 100%" in html
    assert "viewport" in html
