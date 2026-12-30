from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from ..auth.decorators import login_required
from ..errors import error_response
from ..extensions import db
from ..models import Category, Item, Location, User
from ..services.attributes import AttributeValidationError, validate_item_attributes

bp = Blueprint("api_items", __name__)

_CREATE_FIELDS = {
    "name", "price", "serial_number", "manufacturer", "description",
    "category_id", "location_id", "responsible_id", "attributes",
}
_EDIT_FIELDS = {
    "name", "price", "serial_number", "manufacturer", "description",
    "attributes", "active",
}
_TEXT_FIELDS = {"serial_number", "manufacturer", "description", "status"}


def serialize_item(item: Item) -> dict:
    return {
        "id": item.id,
        "name": item.name,
        "price": float(item.price),
        "serial_number": item.serial_number,
        "manufacturer": item.manufacturer,
        "description": item.description,
        "category_id": item.category_id,
        "kind": item.category.kind,
        "location_id": item.location_id,
        "responsible_id": item.responsible_id,
        "attributes": item.attributes or {},
        "stock": item.stock,
        "status": item.status,
        "active": item.active,
    }


def _bad_request(message, field=None):
    return error_response("bad_request", message, 400, {"field": field} if field else {})


def _json_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def _validate_reference(model, value, field, optional=False):
    if optional and value is None:
        return None, None
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None, _bad_request(f"{field} must be a positive integer", field)
    record = db.session.get(model, value)
    if record is None:
        return None, error_response("not_found", f"{field} not found", 404, {"field": field})
    return record, None


def _validate_text(data, field, required=False, max_length=None):
    if field not in data:
        if required:
            return None, _bad_request(f"{field} is required", field)
        return None, None
    value = data[field]
    if field == "name":
        if not isinstance(value, str) or not value.strip():
            return None, _bad_request("name must be a non-empty string", field)
        value = value.strip()
    elif value is not None and not isinstance(value, str):
        return None, _bad_request(f"{field} must be a string or null", field)
    if max_length is not None and value is not None and len(value) > max_length:
        return None, _bad_request(f"{field} must be at most {max_length} characters", field)
    return value, None


def _validate_price(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return None, _bad_request("price must be a non-negative number", "price")
    try:
        price = Decimal(str(value))
    except (InvalidOperation, ValueError):
        price = None
    if price is None or not price.is_finite() or price < 0:
        return None, _bad_request("price must be a non-negative number", "price")
    return price, None


def _validate_payload(data, *, creating):
    allowed = _CREATE_FIELDS if creating else _EDIT_FIELDS
    unknown = set(data) - allowed
    if unknown:
        return None, _bad_request(f"Unknown or unsupported field(s): {', '.join(sorted(unknown))}")
    if not data and not creating:
        return None, _bad_request("At least one field must be provided")

    values = {}
    if creating or "name" in data:
        value, error = _validate_text(data, "name", required=creating, max_length=160)
        if error:
            return None, error
        if "name" in data:
            values["name"] = value
    if creating or "price" in data:
        if creating and "price" not in data:
            values["price"] = Decimal("0")
        else:
            value, error = _validate_price(data.get("price"))
            if error:
                return None, error
            values["price"] = value
    for field, max_length in (("serial_number", 120), ("manufacturer", 120), ("description", None), ("status", 30)):
        if field in data:
            value, error = _validate_text(data, field, max_length=max_length)
            if error:
                return None, error
            values[field] = value

    for field, model, optional in (("category_id", Category, False), ("location_id", Location, True), ("responsible_id", User, True)):
        if field in data or (creating and field == "category_id"):
            if field not in data:
                return None, _bad_request("category_id is required", field)
            record, error = _validate_reference(model, data[field], field, optional=optional)
            if error:
                return None, error
            values[field] = None if record is None else record.id
            if field == "category_id":
                values["_category"] = record

    if "attributes" in data:
        if not isinstance(data["attributes"], dict):
            return None, _bad_request("attributes must be an object", "attributes")
        values["attributes"] = data["attributes"]
    elif creating:
        values["attributes"] = {}
    if "active" in data:
        if not isinstance(data["active"], bool):
            return None, _bad_request("active must be a boolean", "active")
        values["active"] = data["active"]
    return values, None


@bp.get("/items")
@login_required
def list_items():
    query = Item.query
    kind = request.args.get("kind")
    if kind is not None:
        if kind not in {"mercancia", "enser"}:
            return _bad_request("kind must be 'mercancia' or 'enser'", "kind")
        query = query.join(Category).filter(Category.kind == kind)
    for field, model in (("category_id", Category), ("location_id", Location)):
        raw = request.args.get(field)
        if raw is not None:
            try:
                value = int(raw)
            except ValueError:
                return _bad_request(f"{field} must be a positive integer", field)
            if value <= 0:
                return _bad_request(f"{field} must be a positive integer", field)
            query = query.filter(getattr(Item, field) == value)
    status = request.args.get("status")
    if status is not None:
        query = query.filter(Item.status == status)
    active = request.args.get("active", "true").strip().lower()
    if active not in {"true", "false"}:
        return _bad_request("active must be 'true' or 'false'", "active")
    query = query.filter(Item.active.is_(active == "true"))
    search = request.args.get("q")
    if search is not None:
        needle = f"%{search.strip()}%"
        query = query.filter(or_(Item.name.ilike(needle), Item.serial_number.ilike(needle), Item.manufacturer.ilike(needle)))
    try:
        page = int(request.args.get("page", "1"))
        page_size = int(request.args.get("page_size", "25"))
    except ValueError:
        return _bad_request("page and page_size must be integers")
    if page < 1:
        return _bad_request("page must be at least 1", "page")
    if page_size < 1 or page_size > 100:
        return _bad_request("page_size must be between 1 and 100", "page_size")
    total = query.count()
    items = query.order_by(Item.id).offset((page - 1) * page_size).limit(page_size).all()
    return jsonify({"items": [serialize_item(item) for item in items], "total": total, "page": page, "page_size": page_size})


@bp.post("/items")
@login_required
def create_item():
    data = _json_object()
    if data is None:
        return _bad_request("A JSON object is required")
    values, error = _validate_payload(data, creating=True)
    if error:
        return error
    category = values.pop("_category")
    try:
        values["attributes"] = validate_item_attributes(category, values.get("attributes", {}))
    except AttributeValidationError as exc:
        return _bad_request(str(exc), exc.field)
    values["stock"] = 0
    if category.kind == "enser" and "status" not in values:
        values["status"] = "activo"
    item = Item(**values)
    db.session.add(item)
    db.session.commit()
    return jsonify(serialize_item(item)), 201


@bp.get("/items/<int:item_id>")
@login_required
def get_item(item_id):
    item = db.session.get(Item, item_id)
    if item is None:
        return error_response("not_found", "Item not found", 404)
    return jsonify(serialize_item(item))


@bp.patch("/items/<int:item_id>")
@login_required
def update_item(item_id):
    item = db.session.get(Item, item_id)
    if item is None:
        return error_response("not_found", "Item not found", 404)
    data = _json_object()
    if data is None:
        return _bad_request("A JSON object is required")
    values, error = _validate_payload(data, creating=False)
    if error:
        return error
    values.pop("_category", None)
    if "attributes" in data:
        try:
            values["attributes"] = validate_item_attributes(
                item.category, values["attributes"], existing=item.attributes or {}
            )
        except AttributeValidationError as exc:
            return _bad_request(str(exc), exc.field)
    for field, value in values.items():
        setattr(item, field, value)
    db.session.commit()
    return jsonify(serialize_item(item))
