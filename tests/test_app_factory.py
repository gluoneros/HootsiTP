import pytest
from flask import abort
from sqlalchemy.dialects.postgresql import JSONB

from hootsitp import create_app, db
from hootsitp.errors import error_response
from hootsitp.models import Category, CategoryField, Item, Location, Movement, User


def test_factory_config_and_health(client, app):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
    assert app.extensions["sqlalchemy"] is db


def test_config_reads_environment_and_override(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///from-env.db")
    monkeypatch.setenv("SECRET_KEY", "environment-test-key")
    monkeypatch.setenv("BCRYPT_LOG_ROUNDS", "13")
    app = create_app({"TESTING": True})
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///from-env.db"
    assert app.secret_key == "environment-test-key"
    assert app.config["BCRYPT_LOG_ROUNDS"] == 13

    overridden = create_app({"TESTING": True, "DATABASE_URL": "sqlite://", "SECRET_KEY": "override"})
    assert overridden.config["SQLALCHEMY_DATABASE_URI"] == "sqlite://"
    assert overridden.secret_key == "override"


def test_item_model_has_base_and_dynamic_fields():
    columns = Item.__table__.columns
    for name in ("name", "price", "serial_number", "manufacturer", "description"):
        assert name in columns
    assert "mac_address" not in columns
    assert isinstance(columns.attributes.type._variant_mapping["postgresql"], JSONB)
    assert columns.stock.default.arg == 0
    assert columns.status.nullable
    assert columns.active.default.arg is True
    assert {User, Location, Category, CategoryField, Item, Movement}


@pytest.mark.parametrize("status,code", [(400, "bad_request"), (401, "unauthorized"), (403, "forbidden"), (404, "not_found"), (409, "conflict")])
def test_api_http_errors_are_uniform_json(app, client, status, code):
    @app.get(f"/api/test/{status}")
    def failing_route():
        abort(status, description="test error")

    response = client.get(f"/api/test/{status}")
    assert response.status_code == status
    assert response.get_json() == {"error": {"code": code, "message": "test error", "details": {}}}
    assert response.mimetype == "application/json"


def test_error_response_shape_and_html_404(app, client):
    with app.test_request_context("/api/example"):
        response, status = error_response("invalid", "bad input", 400, {"field": "name"})
        assert status == 400
        assert response.get_json() == {"error": {"code": "invalid", "message": "bad input", "details": {"field": "name"}}}
    response = client.get("/missing-html-page")
    assert response.status_code == 404
    assert response.mimetype == "text/html"


def test_missing_database_url_fails_outside_testing(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("TESTING", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL is required"):
        create_app()


def test_configured_models_create_schema(db_session):
    assert {"users", "locations", "categories", "category_fields", "items", "movements"}.issubset(
        set(db.metadata.tables)
    )
