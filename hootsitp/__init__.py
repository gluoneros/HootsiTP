import os

from flask import Flask, jsonify
from flask_migrate import Migrate

from .config import Config, TestingConfig
from .errors import register_error_handlers
from .extensions import db


def create_app(config_override: dict | None = None) -> Flask:
    # Templates and static assets live at the repo root, next to the package.
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.from_object(TestingConfig if os.environ.get("TESTING", "").lower() in {"1", "true", "yes"} else Config)
    Config.load_environment(app)
    if config_override:
        overrides = dict(config_override)
        if "DATABASE_URL" in overrides and "SQLALCHEMY_DATABASE_URI" not in overrides:
            overrides["SQLALCHEMY_DATABASE_URI"] = overrides.pop("DATABASE_URL")
        app.config.update(overrides)

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        if not app.testing:
            raise RuntimeError("DATABASE_URL is required unless TESTING is enabled")
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"

    db.init_app(app)
    register_error_handlers(app)

    # Importing models registers their tables on the shared metadata for Alembic autogeneration.
    from . import models  # noqa: F401

    Migrate(app, db)

    from .cli import register_cli
    register_cli(app)

    from .api import register_api
    from .web import web_bp

    register_api(app)
    app.register_blueprint(web_bp)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    return app
