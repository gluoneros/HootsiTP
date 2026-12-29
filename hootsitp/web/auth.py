from flask import Blueprint, redirect, render_template, request, session, url_for

from ..auth.security import verify_password
from ..extensions import db
from ..models import User

bp = Blueprint("web_auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first() if email else None
        if user is None or not user.active or not password or not verify_password(password, user.password_hash):
            error = "Correo o contraseña inválidos."
        else:
            session.clear()
            session["user_id"] = user.id
            return redirect(url_for("health"))
    return render_template("login.html", error=error)


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("web.web_auth.login"))
