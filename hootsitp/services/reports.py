"""Aggregates and filtered listings for the web dashboard (RF-010, RF-011)."""

from sqlalchemy import func, or_

from ..extensions import db
from ..models import Category, Item, Location

PAGE_SIZE = 25
STATUS_ORDER = ("activo", "desgastado", "de_baja")
NO_LOCATION = "Sin ubicacion"


class DashboardFilterError(ValueError):
    """Invalid filter value; the web view renders it as a visible 400."""

    def __init__(self, message: str, field: str | None = None):
        super().__init__(message)
        self.field = field


def _positive_int(args: dict, field: str) -> int | None:
    raw = args.get(field)
    if raw is None or raw == "":
        return None
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise DashboardFilterError(f"{field} debe ser un entero positivo", field) from None
    if value <= 0:
        raise DashboardFilterError(f"{field} debe ser un entero positivo", field)
    return value


def _filter_items_query(args: dict):
    # Mirrors the validation rules of GET /api/v1/items so web and API agree (RF-010).
    query = Item.query
    kind = args.get("kind")
    if kind is not None and kind != "":
        if kind not in {"mercancia", "enser"}:
            raise DashboardFilterError("kind debe ser 'mercancia' o 'enser'", "kind")
        query = query.join(Category).filter(Category.kind == kind)
    for field in ("category_id", "location_id"):
        value = _positive_int(args, field)
        if value is not None:
            query = query.filter(getattr(Item, field) == value)
    status = args.get("status")
    if status:
        query = query.filter(Item.status == status)
    active = (args.get("active") or "true").strip().lower()
    if active not in {"true", "false"}:
        raise DashboardFilterError("active debe ser 'true' o 'false'", "active")
    query = query.filter(Item.active.is_(active == "true"))
    search = args.get("q")
    if search:
        needle = f"%{search.strip()}%"
        query = query.filter(
            or_(Item.name.ilike(needle), Item.serial_number.ilike(needle), Item.manufacturer.ilike(needle))
        )
    page = _positive_int(args, "page") or 1
    try:
        page_size = int(args.get("page_size") or PAGE_SIZE)
    except (TypeError, ValueError):
        raise DashboardFilterError("page_size debe ser un entero", "page_size") from None
    if page_size < 1 or page_size > 100:
        raise DashboardFilterError("page_size debe estar entre 1 y 100", "page_size")
    return query, page, page_size


def _category_totals() -> list[dict]:
    # Global summary: filters never touch it (CA-3).
    rows = (
        db.session.query(Category, func.count(Item.id), func.coalesce(func.sum(Item.stock), 0))
        .join(Item, Item.category_id == Category.id)
        .filter(Item.active.is_(True))
        .group_by(Category.id)
        .order_by(Category.name)
        .all()
    )
    return [
        {
            "id": category.id,
            "name": category.name,
            "kind": category.kind,
            "items_count": count,
            # Only merchandise has stock; enser categories report 0 (RF-011).
            "stock_total": int(stock) if category.kind == "mercancia" else 0,
        }
        for category, count, stock in rows
    ]


def _enser_status_counts() -> list[dict]:
    rows = (
        db.session.query(Item.status, func.count(Item.id))
        .join(Category, Item.category_id == Category.id)
        .filter(Category.kind == "enser", Item.active.is_(True))
        .group_by(Item.status)
        .all()
    )
    counts = {(status or ""): count for status, count in rows}
    result = [{"status": status, "count": counts.pop(status, 0)} for status in STATUS_ORDER]
    result.extend({"status": status or "sin_estado", "count": count} for status, count in sorted(counts.items()))
    return result


def _enser_location_counts() -> list[dict]:
    rows = (
        db.session.query(func.coalesce(Location.name, NO_LOCATION), func.count(Item.id))
        .join(Category, Item.category_id == Category.id)
        .outerjoin(Location, Item.location_id == Location.id)
        .filter(Category.kind == "enser", Item.active.is_(True))
        .group_by(func.coalesce(Location.name, NO_LOCATION))
        .order_by(func.coalesce(Location.name, NO_LOCATION))
        .all()
    )
    return [{"location": name, "count": count} for name, count in rows]


def build_dashboard_context(args: dict) -> dict:
    query, page, page_size = _filter_items_query(args or {})
    total = query.count()
    items = query.order_by(Item.id).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "categories": _category_totals(),
        "enser_status": _enser_status_counts(),
        "enser_locations": _enser_location_counts(),
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }