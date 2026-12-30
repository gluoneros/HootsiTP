from flask import Blueprint, jsonify, request

from ..auth.decorators import get_current_user, login_required
from ..errors import error_response
from ..extensions import db
from ..models import Item, Movement
from ..services.movements import (
    InsufficientStockError,
    register_enser_movement,
    register_merchandise_movement,
)

bp = Blueprint("api_movements", __name__)


def _bad_request(message, field=None):
    return error_response("bad_request", message, 400, {"field": field} if field else {})


def _serialize_movement(movement):
    return {
        "id": movement.id,
        "item_id": movement.item_id,
        "type": movement.type,
        "quantity": movement.quantity,
        "reason": movement.reason,
        "user": {"id": movement.user.id, "name": movement.user.name},
        "created_at": movement.created_at.isoformat() if movement.created_at else None,
        "location": None if movement.location is None else {
            "id": movement.location.id,
            "name": movement.location.name,
        },
        "location_id": movement.location_id,
        "event": movement.event,
        "status": movement.status,
        "responsible_id": movement.responsible_id,
        "responsible": None if movement.responsible is None else {
            "id": movement.responsible.id,
            "name": movement.responsible.name,
        },
    }


@bp.post("/items/<int:item_id>/movements")
@login_required
def create_movement(item_id):
    item = db.session.get(Item, item_id)
    if item is None:
        return error_response("not_found", "Item not found", 404)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _bad_request("A JSON object is required")
    if item.category.kind != "mercancia":
        return _create_enser_movement(item, data)
    if set(data) - {"type", "quantity", "reason", "location_id"}:
        return _bad_request("Unknown or unsupported field(s)")
    move_type = data.get("type")
    if move_type not in {"in", "out"}:
        return _bad_request("type must be 'in' or 'out'", "type")
    quantity = data.get("quantity")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return _bad_request("quantity must be a positive integer", "quantity")
    reason = data.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        return _bad_request("reason must be a non-empty string", "reason")
    location_id = data.get("location_id")
    if location_id is not None and (isinstance(location_id, bool) or not isinstance(location_id, int) or location_id <= 0):
        return _bad_request("location_id must be a positive integer", "location_id")
    user = get_current_user()
    try:
        movement, updated_item = register_merchandise_movement(
            item_id, user.id, move_type, quantity, reason, location_id
        )
    except LookupError as exc:
        return error_response("not_found", str(exc), 404)
    except ValueError as exc:
        return _bad_request(str(exc))
    except InsufficientStockError:
        return error_response("stock_insufficient", "Insufficient stock for this withdrawal", 409)
    return jsonify({"movement": _serialize_movement(movement), "stock": updated_item.stock}), 201


def _create_enser_movement(item, data):
    if set(data) - {"event", "status", "location_id", "responsible_id", "reason"}:
        return _bad_request("Unknown or unsupported field(s)")
    event = data.get("event")
    if event not in {"estado", "reasignacion", "baja"}:
        return _bad_request("event must be one of 'estado', 'reasignacion' or 'baja'", "event")
    reason = data.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        return _bad_request("reason must be a non-empty string", "reason")
    user = get_current_user()
    try:
        movement, updated_item = register_enser_movement(
            item.id, user.id, event,
            status=data.get("status"),
            location_id=data.get("location_id"),
            responsible_id=data.get("responsible_id"),
            reason=reason,
        )
    except LookupError as exc:
        return error_response("not_found", str(exc), 404)
    except ValueError as exc:
        return _bad_request(str(exc))
    return jsonify({
        "movement": _serialize_movement(movement),
        "status": updated_item.status,
        "location_id": updated_item.location_id,
        "responsible_id": updated_item.responsible_id,
        "active": updated_item.active,
    }), 201


@bp.get("/items/<int:item_id>/movements")
@login_required
def list_movements(item_id):
    if db.session.get(Item, item_id) is None:
        return error_response("not_found", "Item not found", 404)
    try:
        page = int(request.args.get("page", "1"))
        page_size = int(request.args.get("page_size", "25"))
    except ValueError:
        return _bad_request("page and page_size must be integers")
    if page < 1:
        return _bad_request("page must be at least 1", "page")
    if page_size < 1 or page_size > 100:
        return _bad_request("page_size must be between 1 and 100", "page_size")
    query = Movement.query.filter_by(item_id=item_id)
    total = query.count()
    movements = query.order_by(Movement.created_at, Movement.id).offset((page - 1) * page_size).limit(page_size).all()
    return jsonify({
        "movements": [_serialize_movement(movement) for movement in movements],
        "total": total,
        "page": page,
        "page_size": page_size,
    })
