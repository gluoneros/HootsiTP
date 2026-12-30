import re

from flask import Blueprint, Response, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import login_required, roles_required
from ..errors import error_response
from ..extensions import db
from ..models import Category, CategoryField

bp = Blueprint("api_categories", __name__)

_VALID_KINDS = {"mercancia", "enser"}
_CATEGORY_FIELDS = {"name", "kind", "active"}
_FIELD_TYPES = {"text", "number", "date", "boolean", "select"}
_FIELD_CREATE_KEYS = {"key", "label", "type", "required", "options"}
_FIELD_UPDATE_KEYS = {"label", "required", "options", "active"}
_FIELD_KEY_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,79}$")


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


def serialize_field(field: CategoryField) -> dict:
    """Public field representation shared with administration clients."""
    return _serialize_field(field)


def validate_field_payload(data: dict, *, creating: bool) -> tuple[dict | None, Response | None]:
    allowed = _FIELD_CREATE_KEYS if creating else _FIELD_UPDATE_KEYS
    unknown = set(data) - allowed
    if unknown:
        field = sorted(unknown)[0]
        return None, _bad_request(f"Unknown field: {field}", field)
    if not creating and not data:
        return None, _bad_request("At least one field must be provided")

    result = {}
    if creating or "key" in data:
        key = data.get("key")
        if not isinstance(key, str) or _FIELD_KEY_PATTERN.fullmatch(key) is None:
            return None, _bad_request("key must match ^[a-z][a-z0-9_]{0,79}$", "key")
        result["key"] = key
    if creating or "label" in data:
        label = data.get("label")
        if not isinstance(label, str) or not label.strip() or len(label.strip()) > 120:
            return None, _bad_request("label must be a non-empty string of at most 120 characters", "label")
        result["label"] = label.strip()
    if creating or "type" in data:
        field_type = data.get("type")
        if not isinstance(field_type, str) or field_type not in _FIELD_TYPES:
            return None, _bad_request("type must be text, number, date, boolean, or select", "type")
        result["type"] = field_type

    field_type = result.get("type")
    if "required" in data:
        if not isinstance(data["required"], bool):
            return None, _bad_request("required must be a boolean", "required")
        result["required"] = data["required"]
    elif creating:
        result["required"] = False

    options_type = field_type
    if not creating and "type" not in result:
        # PATCH callers validate options against the persisted type in the route.
        options_type = None
    if options_type == "select" and (creating or "options" in data):
        options = data.get("options")
        if (not isinstance(options, list) or not options or
                any(not isinstance(option, str) or not option.strip() for option in options) or
                len(set(options)) != len(options)):
            return None, _bad_request("options must be a non-empty list of unique non-empty strings", "options")
        result["options"] = options
    elif "options" in data:
        if options_type is None:
            # Leave validation for PATCH to the field's stored type.
            result["options"] = data["options"]
        else:
            return None, _bad_request("options is only allowed for select fields", "options")
    elif creating:
        result["options"] = None

    if "active" in data:
        if not isinstance(data["active"], bool):
            return None, _bad_request("active must be a boolean", "active")
        result["active"] = data["active"]
    return result, None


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


@bp.post("/categories/<int:category_id>/fields")
@roles_required("admin")
def create_category_field(category_id: int):
    if db.session.get(Category, category_id) is None:
        return error_response("not_found", "Category not found", 404)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad_request("Request body must be a JSON object")
    values, error = validate_field_payload(data, creating=True)
    if error:
        return error
    if CategoryField.query.filter_by(category_id=category_id, key=values["key"]).first() is not None:
        return error_response("conflict", "A field with this key already exists in the category", 409, {"field": "key"})
    field = CategoryField(category_id=category_id, **values)
    db.session.add(field)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("conflict", "A field with this key already exists in the category", 409, {"field": "key"})
    return jsonify(serialize_field(field)), 201


@bp.patch("/categories/<int:category_id>/fields/<int:field_id>")
@roles_required("admin")
def update_category_field(category_id: int, field_id: int):
    if db.session.get(Category, category_id) is None:
        return error_response("not_found", "Category not found", 404)
    field = db.session.get(CategoryField, field_id)
    if field is None or field.category_id != category_id:
        return error_response("not_found", "Category field not found", 404)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad_request("Request body must be a JSON object")
    values, error = validate_field_payload(data, creating=False)
    if error:
        return error
    if "options" in values:
        options = values["options"]
        if field.type == "select":
            if (not isinstance(options, list) or not options or
                    any(not isinstance(option, str) or not option.strip() for option in options) or
                    len(set(options)) != len(options)):
                return _bad_request("options must be a non-empty list of unique non-empty strings", "options")
        else:
            return _bad_request("options is only allowed for select fields", "options")
    for name, value in values.items():
        setattr(field, name, value)
    db.session.commit()
    return jsonify(serialize_field(field))
