from ..extensions import db
from ..models import Category, Item, Location, Movement


class InsufficientStockError(Exception):
    """Raised after rolling back a merchandise withdrawal that exceeds stock."""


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
