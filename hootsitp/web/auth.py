from flask import Blueprint, redirect, render_template, request, session, url_for

from ..auth.security import verify_password
from ..extensions import db
from ..models import User

bp = Blueprint("web_auth", __name__)


def _safe_next(target: str | None) -> str:
    # Only same-site absolute paths; `//` and `/\` are protocol-relative (open redirect).
    if target and target.startswith("/") and not target.startswith("//") and not target.startswith("/\\"):
        return target
    return url_for("web.web_views.dashboard")


@bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    next_value = request.values.get("next", "")
    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first() if email else None
        if user is None or not user.active or not password or not verify_password(password, user.password_hash):
            error = "Correo o contraseña inválidos."
        else:
            session.clear()
            session["user_id"] = user.id
            return redirect(_safe_next(next_value))
    return render_template("login.html", error=error, next=next_value)


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("web.web_auth.login"))
