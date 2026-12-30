from pathlib import Path

from sqlalchemy import inspect

from hootsitp import create_app, db
from hootsitp.auth.security import verify_password
from hootsitp.models import User


ROOT = Path(__file__).resolve().parents[1]


def _app(database_url):
    return create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": database_url,
            "SECRET_KEY": "test-only",
            "BCRYPT_LOG_ROUNDS": 4,
        }
    )


def test_migration_creates_all_tables_constraints_and_indexes_and_is_repeatable(tmp_path):
    db_path = tmp_path / "migration.sqlite"
    app = _app(f"sqlite:///{db_path}")
    runner = app.test_cli_runner()

    first = runner.invoke(args=["db", "upgrade"])
    second = runner.invoke(args=["db", "upgrade"])

    assert first.exit_code == 0, first.output
    assert second.exit_code == 0, second.output
    with app.app_context():
        inspector = inspect(db.engine)
        assert {"users", "locations", "categories", "category_fields", "items", "movements"}.issubset(
            set(inspector.get_table_names())
        )
        assert {"ix_users_email"} <= {i["name"] for i in inspector.get_indexes("users")}
        assert {"ix_category_fields_category_id"} <= {
            i["name"] for i in inspector.get_indexes("category_fields")
        }
        assert {"ix_items_category_id", "ix_items_location_id", "ix_items_responsible_id"} <= {
            i["name"] for i in inspector.get_indexes("items")
        }
        assert {"ix_movements_item_id"} <= {i["name"] for i in inspector.get_indexes("movements")}
        assert "ck_users_role" in {c["name"] for c in inspector.get_check_constraints("users")}
        assert "ck_categories_kind" in {c["name"] for c in inspector.get_check_constraints("categories")}


def test_bootstrap_creates_admin_with_bcrypt_then_is_idempotent(app, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.test")
    monkeypatch.setenv("ADMIN_PASSWORD", "safe-passphrase")
    monkeypatch.setenv("ADMIN_NAME", "Initial Admin")
    with app.app_context():
        from hootsitp.cli import ensure_bootstrap_admin

        assert ensure_bootstrap_admin() is True
        user = User.query.filter_by(email="admin@example.test").one()
        original_hash = user.password_hash
        assert user.name == "Initial Admin"
        assert user.role == "admin" and user.active is True
        assert verify_password("safe-passphrase", user.password_hash)
        assert ensure_bootstrap_admin() is False
        assert User.query.count() == 1
        assert user.password_hash == original_hash


def test_bootstrap_cli_skips_incomplete_credentials_without_logging_secrets(app, monkeypatch):
    monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    monkeypatch.setenv("ADMIN_PASSWORD", "private-secret-value")
    result = app.test_cli_runner().invoke(args=["bootstrap-admin"])

    assert result.exit_code == 0
    assert "private-secret-value" not in result.output
    with app.app_context():
        assert User.query.count() == 0


def test_bootstrap_rejects_short_password_without_logging_value(app, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "short@example.test")
    monkeypatch.setenv("ADMIN_PASSWORD", "short")
    result = app.test_cli_runner().invoke(args=["bootstrap-admin"])

    assert result.exit_code != 0
    assert "8 characters" in result.output
    assert "short" not in result.output
    with app.app_context():
        assert User.query.count() == 0


def test_bootstrap_cli_existing_email_does_not_change_user(app, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "same@example.test")
    monkeypatch.setenv("ADMIN_PASSWORD", "initial-pass")
    runner = app.test_cli_runner()
    assert runner.invoke(args=["bootstrap-admin"]).exit_code == 0
    with app.app_context():
        user = User.query.one()
        original = (user.name, user.password_hash, user.role, user.active)
    monkeypatch.setenv("ADMIN_PASSWORD", "replacement-pass")
    monkeypatch.setenv("ADMIN_NAME", "Changed Name")
    result = runner.invoke(args=["bootstrap-admin"])
    assert result.exit_code == 0
    with app.app_context():
        user = User.query.one()
        assert (user.name, user.password_hash, user.role, user.active) == original


def test_bootstrapped_admin_can_log_in_through_api_and_web(app, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "login-admin@example.test")
    monkeypatch.setenv("ADMIN_PASSWORD", "bootstrap-password")
    result = app.test_cli_runner().invoke(args=["bootstrap-admin"])
    assert result.exit_code == 0

    client = app.test_client()
    api_response = client.post(
        "/api/v1/auth/login",
        json={"email": "login-admin@example.test", "password": "bootstrap-password"},
    )
    assert api_response.status_code == 200
    assert api_response.get_json()["role"] == "admin"
    client.post("/logout")
    web_response = client.post(
        "/login",
        data={"email": "login-admin@example.test", "password": "bootstrap-password"},
    )
    assert web_response.status_code == 302


def test_entrypoint_and_compose_bootstrap_configuration():
    entrypoint = (ROOT / "docker-entrypoint.sh").read_text()
    compose = (ROOT / "docker-compose.yml").read_text().split("  postgres:", maxsplit=1)[0]
    env_example = (ROOT / ".env.example").read_text()

    assert "set -e" in entrypoint
    assert "flask --app wsgi db upgrade" in entrypoint
    assert "flask --app wsgi bootstrap-admin" in entrypoint
    assert 'exec "$@"' in entrypoint
    for variable in ("ADMIN_EMAIL", "ADMIN_PASSWORD", "ADMIN_NAME"):
        assert f"{variable}: ${{{variable}:-" in compose
        assert f"{variable}=" in env_example
    password = next(line.split("=", 1)[1] for line in env_example.splitlines() if line.startswith("ADMIN_PASSWORD="))
    assert len(password) >= 8

