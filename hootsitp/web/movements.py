from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..auth.decorators import get_current_user, login_required
from ..extensions import db
from ..models import Item, Location, Movement, User
from ..services.movements import (
    InsufficientStockError,
    register_enser_movement,
    register_merchandise_movement,
)

bp = Blueprint("web_movements", __name__)


def _options():
    return {
        "locations": Location.query.filter_by(active=True).order_by(Location.name).all(),
        "users": User.query.filter_by(active=True).order_by(User.name).all(),
    }


def _positive_id(raw, field, *, optional=False):
    if optional and not raw:
        return None
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValueError(f"{field} debe ser un entero positivo")
    if value <= 0:
        raise ValueError(f"{field} debe ser un entero positivo")
    return value


def _page(item, *, error=None, status=200):
    history = (Movement.query.filter_by(item_id=item.id)
               .order_by(Movement.created_at.asc(), Movement.id.asc()).all())
    return render_template("items/movements.html", item=item, movements=history,
                           error=error, values=request.form if request.method == "POST" else {},
                           **_options()), status


@bp.route("/items/<int:item_id>/movements", methods=["GET", "POST"])
@login_required
def item_movements(item_id):
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)
    if request.method == "GET":
        return _page(item)

    reason = request.form.get("reason", "").strip()
    if not reason:
        return _page(item, error="El motivo es obligatorio", status=400)
    user = get_current_user()
    try:
        if item.category.kind == "mercancia":
            move_type = request.form.get("type", "")
            if move_type not in {"in", "out"}:
                raise ValueError("type debe ser in o out")
            quantity_raw = request.form.get("quantity", "")
            try:
                quantity = int(quantity_raw)
            except (TypeError, ValueError):
                raise ValueError("quantity debe ser un entero positivo")
            if quantity <= 0 or str(quantity) != quantity_raw.strip():
                raise ValueError("quantity debe ser un entero positivo")
            location_id = _positive_id(request.form.get("location_id", ""), "location_id")
            location = db.session.get(Location, location_id)
            if location is None or not location.active:
                raise LookupError("La ubicación no existe o está inactiva")
            register_merchandise_movement(item.id, user.id, move_type, quantity, reason, location_id)
        else:
            event = request.form.get("event", "")
            if event not in {"estado", "reasignacion", "baja"}:
                raise ValueError("Selecciona un evento válido")
            status = request.form.get("status") or None
            location_raw = request.form.get("location_id", "")
            responsible_raw = request.form.get("responsible_id", "")
            location_id = _positive_id(location_raw, "location_id", optional=True)
            responsible_id = _positive_id(responsible_raw, "responsible_id", optional=True)
            for model, record_id, label in ((Location, location_id, "ubicación"), (User, responsible_id, "responsable")):
                record = db.session.get(model, record_id) if record_id is not None else None
                if record_id is not None and (record is None or not record.active):
                    raise LookupError(f"El {label} no existe o está inactivo")
            if event == "estado" and not status:
                raise ValueError("Selecciona el estado")
            if event == "reasignacion" and location_id is None and responsible_id is None:
                raise ValueError("La reasignación requiere ubicación o responsable")
            register_enser_movement(item.id, user.id, event, status=status,
                                    location_id=location_id, responsible_id=responsible_id,
                                    reason=reason)
    except InsufficientStockError:
        return _page(item, error="Stock insuficiente", status=409)
    except LookupError as exc:
        return _page(item, error=str(exc), status=404)
    except ValueError as exc:
        return _page(item, error=str(exc), status=400)

    flash("Movimiento registrado correctamente.", "success")
    return redirect(url_for("web.web_movements.item_movements", item_id=item.id), code=303)
