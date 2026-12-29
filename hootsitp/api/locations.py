from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import login_required, roles_required
from ..errors import error_response
from ..extensions import db
from ..models import Location

bp = Blueprint("api_locations", __name__)

_LOCATION_FIELDS = {"name", "area", "description", "active"}


def serialize_location(location: Location) -> dict:
    return {
        "id": location.id,
        "name": location.name,
        "area": location.area,
        "description": location.description,
        "active": location.active,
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


def _validate_area(value):
    if value is None:
        return None, None
    if not isinstance(value, str):
        return None, _bad_request("area must be a string", "area")
    if len(value) > 120:
        return None, _bad_request("area must be at most 120 characters", "area")
    return value, None


def _validate_description(value):
    if value is None:
        return None, None
    if not isinstance(value, str):
        return None, _bad_request("description must be a string", "description")
    return value, None


@bp.get("/locations")
@login_required
def list_locations():
    active_param = request.args.get("active")
    query = Location.query
    if active_param is None:
        # Default contract: only active locations unless a filter is requested.
        query = query.filter_by(active=True)
    else:
        normalized = active_param.strip().lower()
        if normalized == "true":
            query = query.filter_by(active=True)
        elif normalized == "false":
            query = query.filter_by(active=False)
        else:
            return _bad_request("active must be 'true' or 'false'", "active")
    locations = query.order_by(Location.id).all()
    return jsonify([serialize_location(location) for location in locations])


@bp.post("/locations")
@roles_required("admin")
def create_location():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad_request("Request body must be a JSON object")
    unknown = set(data) - _LOCATION_FIELDS - {"id"}
    if unknown:
        return _bad_request(f"Unknown field(s): {', '.join(sorted(unknown))}")
    if "name" not in data:
        return _bad_request("name is required", "name")

    name, error = _validate_name(data.get("name"))
    if error:
        return error
    area, error = _validate_area(data.get("area"))
    if error:
        return error
    description, error = _validate_description(data.get("description"))
    if error:
        return error

    if Location.query.filter_by(name=name).first() is not None:
        return error_response("conflict", "A location with this name already exists", 409, {"field": "name"})

    location = Location(name=name, area=area, description=description)
    db.session.add(location)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("conflict", "A location with this name already exists", 409, {"field": "name"})
    return jsonify(serialize_location(location)), 201


@bp.patch("/locations/<int:location_id>")
@roles_required("admin")
def update_location(location_id: int):
    location = db.session.get(Location, location_id)
    if location is None:
        return error_response("not_found", "Location not found", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad_request("Request body must be a JSON object")
    if not data:
        return _bad_request("At least one field must be provided")
    unknown = set(data) - _LOCATION_FIELDS
    if unknown:
        return _bad_request(f"Unknown field(s): {', '.join(sorted(unknown))}")

    if "name" in data:
        name, error = _validate_name(data.get("name"))
        if error:
            return error
        duplicate = Location.query.filter(
            Location.name == name, Location.id != location_id
        ).first()
        if duplicate is not None:
            return error_response("conflict", "A location with this name already exists", 409, {"field": "name"})
        location.name = name

    if "area" in data:
        area, error = _validate_area(data.get("area"))
        if error:
            return error
        location.area = area

    if "description" in data:
        description, error = _validate_description(data.get("description"))
        if error:
            return error
        location.description = description

    if "active" in data:
        active = data.get("active")
        if not isinstance(active, bool):
            return _bad_request("active must be a boolean", "active")
        location.active = active

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("conflict", "A location with this name already exists", 409, {"field": "name"})
    return jsonify(serialize_location(location))
