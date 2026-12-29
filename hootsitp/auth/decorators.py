from functools import wraps

from flask import redirect, request, session

from ..errors import error_response
from ..extensions import db
from ..models import User


def get_current_user() -> User | None:
    user_id = session.get("user_id")
    if user_id is None:
        return None
    user = db.session.get(User, user_id)
    return user if user is not None and user.active else None


def _unauthorized():
    if request.path.startswith("/api/"):
        return error_response("unauthorized", "Authentication required", 401)
    return redirect("/login")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if get_current_user() is None:
            session.pop("user_id", None)
            return _unauthorized()
        return view(*args, **kwargs)

    return wrapped


def roles_required(*roles: str):
    def decorate(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            user = get_current_user()
            if user is None:
                return _unauthorized()
            if user.role not in roles:
                if request.path.startswith("/api/"):
                    return error_response("forbidden", "Insufficient permissions", 403)
                return "Forbidden", 403
            return view(*args, **kwargs)

        return wrapped

    return decorate
