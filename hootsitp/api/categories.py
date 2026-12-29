from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import login_required, roles_required
from ..errors import error_response
from ..extensions import db
from ..models import Category, CategoryField

bp = Blueprint("api_categories", __name__)

_VALID_KINDS = {"mercancia", "enser"}
_CATEGORY_FIELDS = {"name", "kind", "active"}


def _serialize_field(field: CategoryField) -> dict:
    return {
        "id": field.id,
        "key": field.key,
        "label": field.label,
        "type": field.type,
        "required": field.required,
        "options": field.options,
        "active": field.active,
    }


def serialize_category(category: Category) -> dict:
    return {
        "id": category.id,
        "name": category.name,
        "kind": category.kind,
        "active": category.active,
        "fields": [_serialize_field(field) for field in sorted(category.fields, key=lambda item: item.id)],
    }


def _bad_request(message: str, field: str | None = None):
    details = {"field": field} if field else {}
    return error_response("bad_request", message, 400, details)


def _validate_name(value):
    if not isinstance(value, str) or not value.strip():
        return None, _bad_request("name is required and must be a non-empty string", "name")
    name = value.strip()
    if len(name) > 120:
        return None, _bad_request("name must be at most 120 characters", "name")
    return name, None


@bp.get("/categories")
@login_required
def list_categories():
    query = Category.query
    kind = request.args.get("kind")
    if kind is not None:
        if kind not in _VALID_KINDS:
            return _bad_request("kind must be 'mercancia' or 'enser'", "kind")
        query = query.filter_by(kind=kind)

    active_param = request.args.get("active")
    if active_param is None:
        query = query.filter_by(active=True)
    elif active_param.strip().lower() == "true":
        query = query.filter_by(active=True)
    elif active_param.strip().lower() == "false":
        query = query.filter_by(active=False)
    else:
        return _bad_request("active must be 'true' or 'false'", "active")

    categories = query.order_by(Category.id).all()
    return jsonify([serialize_category(category) for category in categories])


@bp.post("/categories")
@roles_required("admin")
def create_category():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad_request("Request body must be a JSON object")
    unknown = set(data) - _CATEGORY_FIELDS - {"id"}
    if unknown:
        return _bad_request(f"Unknown field(s): {', '.join(sorted(unknown))}")

    name, error = _validate_name(data.get("name"))
    if error:
        return error
    kind = data.get("kind")
    if not isinstance(kind, str) or kind not in _VALID_KINDS:
        return _bad_request("kind must be 'mercancia' or 'enser'", "kind")

    if Category.query.filter_by(name=name).first() is not None:
        return error_response("conflict", "A category with this name already exists", 409, {"field": "name"})

    category = Category(name=name, kind=kind)
    db.session.add(category)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("conflict", "A category with this name already exists", 409, {"field": "name"})
    return jsonify(serialize_category(category)), 201


@bp.patch("/categories/<int:category_id>")
@roles_required("admin")
def update_category(category_id: int):
    category = db.session.get(Category, category_id)
    if category is None:
        return error_response("not_found", "Category not found", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad_request("Request body must be a JSON object")
    if not data:
        return _bad_request("At least one field must be provided")
    unknown = set(data) - {"name", "active"}
    if unknown:
        return _bad_request(f"Unknown field(s): {', '.join(sorted(unknown))}")

    if "name" in data:
        name, error = _validate_name(data.get("name"))
        if error:
            return error
        duplicate = Category.query.filter(Category.name == name, Category.id != category_id).first()
        if duplicate is not None:
            return error_response("conflict", "A category with this name already exists", 409, {"field": "name"})
        category.name = name

    if "active" in data:
        active = data.get("active")
        if not isinstance(active, bool):
            return _bad_request("active must be a boolean", "active")
        category.active = active

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("conflict", "A category with this name already exists", 409, {"field": "name"})
    return jsonify(serialize_category(category))
