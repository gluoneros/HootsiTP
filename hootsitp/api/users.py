from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import roles_required
from ..auth.security import hash_password
from ..errors import error_response
from ..extensions import db
from ..models import User

bp = Blueprint("api_users", __name__)

_VALID_ROLES = {"admin", "operador"}


def _serialize_user(user: User) -> dict:
    # Keep an explicit allowlist so credential fields can never leak in API output.
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "active": user.active,
    }


def _json_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


@bp.get("/users")
@roles_required("admin")
def list_users():
    users = User.query.order_by(User.id).all()
    return jsonify([_serialize_user(user) for user in users])


@bp.post("/users")
@roles_required("admin")
def create_user():
    data = _json_object()
    if data is None:
        return error_response("invalid_request", "A JSON object is required", 400)

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")
    if not isinstance(name, str) or not name.strip():
        return error_response("invalid_name", "Name is required", 400, {"field": "name"})
    if not isinstance(email, str) or not email.strip():
        return error_response("invalid_email", "Email is required", 400, {"field": "email"})
    if not isinstance(password, str) or len(password) < 8:
        return error_response("invalid_password", "Password must contain at least 8 characters", 400, {"field": "password"})
    if not isinstance(role, str) or role not in _VALID_ROLES:
        return error_response("invalid_role", "Role must be admin or operador", 400, {"field": "role"})

    normalized_email = email.strip()
    if User.query.filter_by(email=normalized_email).first() is not None:
        return error_response("email_exists", "A user with this email already exists", 409, {"field": "email"})

    user = User(
        name=name.strip(),
        email=normalized_email,
        password_hash=hash_password(password),
        role=role,
        active=True,
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("email_exists", "A user with this email already exists", 409, {"field": "email"})
    return jsonify(_serialize_user(user)), 201


@bp.patch("/users/<int:user_id>")
@roles_required("admin")
def update_user(user_id: int):
    data = _json_object()
    if data is None:
        return error_response("invalid_request", "A JSON object is required", 400)
    allowed_fields = {"name", "role", "active"}
    if not data or set(data) - allowed_fields:
        return error_response("invalid_fields", "Provide one or more supported user fields", 400)

    user = db.session.get(User, user_id)
    if user is None:
        return error_response("not_found", "User not found", 404)
    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"].strip():
            return error_response("invalid_name", "Name must not be empty", 400, {"field": "name"})
        user.name = data["name"].strip()
    if "role" in data:
        if not isinstance(data["role"], str) or data["role"] not in _VALID_ROLES:
            return error_response("invalid_role", "Role must be admin or operador", 400, {"field": "role"})
        user.role = data["role"]
    if "active" in data:
        if not isinstance(data["active"], bool):
            return error_response("invalid_active", "Active must be a boolean", 400, {"field": "active"})
        user.active = data["active"]

    db.session.commit()
    return jsonify(_serialize_user(user))
