from ..extensions import db
from ..models import Category, Item, Location, Movement, User


class InsufficientStockError(Exception):
    """Raised after rolling back a merchandise withdrawal that exceeds stock."""


ENSER_EVENTS = {"estado", "reasignacion", "baja"}
ENSER_STATUSES = {"activo", "desgastado", "de_baja"}


def register_enser_movement(
    item_id: int,
    user_id: int,
    event: str,
    *,
    status: str | None = None,
    location_id: int | None = None,
    responsible_id: int | None = None,
    reason: str,
) -> tuple[Movement, Item]:
    item = (
        db.session.query(Item)
        .filter_by(id=item_id)
        .populate_existing()
        .with_for_update()
        .one_or_none()
    )
    if item is None:
        raise LookupError("Item not found")
    category = db.session.get(Category, item.category_id)
    if category is None or category.kind != "enser":
        raise ValueError("Lifecycle events are only available for enser items")
    if event not in ENSER_EVENTS:
        raise ValueError("Event must be one of 'estado', 'reasignacion' or 'baja'")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("Reason must be a non-empty string")
    if event == "estado":
        if status not in ENSER_STATUSES:
            raise ValueError("status must be one of 'activo', 'desgastado' or 'de_baja'")
        item.status = status
    if event == "baja":
        item.status = "de_baja"
        item.active = False
    if event == "reasignacion":
        if status is not None:
            raise ValueError("status is not allowed on reasignacion events")
        if location_id is None and responsible_id is None:
            raise ValueError("reasignacion requires location_id and/or responsible_id")
    if location_id is not None and db.session.get(Location, location_id) is None:
        raise LookupError("Location not found")
    if responsible_id is not None and db.session.get(User, responsible_id) is None:
        raise LookupError("Responsible not found")

    movement = Movement(
        item_id=item.id,
        user_id=user_id,
        location_id=location_id,
        responsible_id=responsible_id,
        event=event,
        status=status if event == "estado" else ("de_baja" if event == "baja" else None),
        reason=reason.strip(),
    )
    if event in {"estado", "reasignacion"}:
        if location_id is not None:
            item.location_id = location_id
        if responsible_id is not None:
            item.responsible_id = responsible_id
    db.session.add(movement)
    db.session.commit()
    return movement, item


def register_merchandise_movement(
    item_id: int,
    user_id: int,
    move_type: str,
    quantity: int,
    reason: str,
    location_id: int | None,
) -> tuple[Movement, Item]:
    item = (
        db.session.query(Item)
        .filter_by(id=item_id)
        .populate_existing()
        .with_for_update()
        .one_or_none()
    )
    if item is None:
        raise LookupError("Item not found")
    category = db.session.get(Category, item.category_id)
    if category is None or category.kind != "mercancia":
        raise ValueError("Movements are only available for merchandise items")
    if move_type not in {"in", "out"}:
        raise ValueError("Movement type must be 'in' or 'out'")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        raise ValueError("Quantity must be a positive integer")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("Reason must be a non-empty string")
    if location_id is not None and db.session.get(Location, location_id) is None:
        raise LookupError("Location not found")

    if move_type == "out" and quantity > item.stock:
        db.session.rollback()
        raise InsufficientStockError

    item.stock += quantity if move_type == "in" else -quantity
    movement = Movement(
        item_id=item.id,
        user_id=user_id,
        location_id=location_id,
        type=move_type,
        quantity=quantity,
        reason=reason.strip(),
    )
    db.session.add(movement)
    db.session.commit()
    return movement, item
