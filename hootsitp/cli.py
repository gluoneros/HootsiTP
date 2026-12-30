import os

import click
from flask import Flask

from .auth.security import hash_password
from .extensions import db
from .models import User


def ensure_bootstrap_admin() -> bool:
    """Create the configured initial administrator if credentials permit it."""
    email = os.environ.get("ADMIN_EMAIL", "").strip()
    password = os.environ.get("ADMIN_PASSWORD", "")
    if not email or not password:
        return False
    if len(password) < 8:
        raise ValueError("ADMIN_PASSWORD must contain at least 8 characters")
    if User.query.filter_by(email=email).first() is not None:
        return False

    admin = User(
        name=os.environ.get("ADMIN_NAME", "Administrador").strip() or "Administrador",
        email=email,
        password_hash=hash_password(password),
        role="admin",
        active=True,
    )
    db.session.add(admin)
    db.session.commit()
    return True


def register_cli(app: Flask) -> None:
    @app.cli.command("bootstrap-admin")
    def bootstrap_admin_command() -> None:
        try:
            created = ensure_bootstrap_admin()
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo("Bootstrap admin created." if created else "Bootstrap admin unchanged.")
