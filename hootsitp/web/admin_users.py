from flask import Blueprint, abort, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import get_current_user, roles_required
from ..auth.security import hash_password
from ..extensions import db
from ..models import User

bp = Blueprint("web_admin_users", __name__)

VALID_ROLES = {"admin", "operador"}


def _page(*, error=None, status=200, submitted=None):
    users = User.query.order_by(User.id).all()
    # Never pass password_hash into the template context; only display-safe fields are read.
    return render_template("admin/users.html", users=users, error=error,
                           status=status, submitted=submitted or {},
                           current_user=get_current_user()), status


def _bool_form(name):
    value = request.form.get(name)
    if value not in {"true", "false"}:
        raise ValueError(f"Activo debe ser verdadero o falso")
    return value == "true"


def _user_payload(*, creating):
    # Edit deliberately has no password/email field so credentials can never change here.
    allowed = {"name", "email", "password", "role"} if creating else {"name", "role", "active"}
    unknown = set(request.form) - allowed
    if unknown:
        raise ValueError(f"Campo no permitido: {sorted(unknown)[0]}")
    name = request.form.get("name", "").strip()
    if not name or len(name) > 120:
        raise ValueError("El nombre es obligatorio y debe tener hasta 120 caracteres")
    values = {"name": name}
    if creating:
        email = request.form.get("email", "").strip()
        if not email:
            raise ValueError("El correo es obligatorio")
        password = request.form.get("password", "")
        if len(password) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")
        role = request.form.get("role")
        if role not in VALID_ROLES:
            raise ValueError("El rol debe ser admin u operador")
        values.update({"email": email, "password": password, "role": role})
    else:
        role = request.form.get("role")
        if role not in VALID_ROLES:
            raise ValueError("El rol debe ser admin u operador")
        values.update({"role": role, "active": _bool_form("active")})
    return values


@bp.get("/admin/users")
@roles_required("admin")
def users_list():
    return _page()


@bp.post("/admin/users")
@roles_required("admin")
def user_create():
    try:
        values = _user_payload(creating=True)
    except ValueError as exc:
        # Drop the password from repopulated input so it never echoes back.
        return _page(error=str(exc), status=400, submitted={**request.form, "password": ""})
    if User.query.filter_by(email=values["email"]).first():
        return _page(error="Ya existe un usuario con ese correo", status=409,
                     submitted={**request.form, "password": ""})
    user = User(name=values["name"], email=values["email"],
                password_hash=hash_password(values["password"]),
                role=values["role"], active=True)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _page(error="Ya existe un usuario con ese correo", status=409,
                     submitted={**request.form, "password": ""})
    return redirect(url_for("web.web_admin_users.users_list"), code=303)


@bp.post("/admin/users/<int:user_id>")
@roles_required("admin")
def user_update(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    try:
        values = _user_payload(creating=False)
    except ValueError as exc:
        return _page(error=str(exc), status=400,
                     submitted={**request.form, "user_id": str(user_id)})
    for key, value in values.items():
        setattr(user, key, value)
    db.session.commit()
    return redirect(url_for("web.web_admin_users.users_list"), code=303)
