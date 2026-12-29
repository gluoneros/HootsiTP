from flask import Blueprint, jsonify, request, session

from ..auth.decorators import login_required
from ..auth.security import verify_password
from ..errors import error_response
from ..extensions import db
from ..models import User

bp = Blueprint("api_auth", __name__)


def _credentials():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, None
    return data.get("email"), data.get("password")


@bp.post("/auth/login")
def login():
    email, password = _credentials()
    user = User.query.filter_by(email=email).first() if isinstance(email, str) else None
    valid = isinstance(password, str) and bool(password) and user is not None
    if not valid or not user.active or not verify_password(password, user.password_hash):
        return error_response("invalid_credentials", "Invalid email or password", 401)
    session.clear()
    session["user_id"] = user.id
    return jsonify({"id": user.id, "name": user.name, "email": user.email, "role": user.role})


@bp.post("/auth/logout")
@login_required
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})
