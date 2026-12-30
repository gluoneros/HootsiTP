from datetime import date
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from flask import Blueprint, abort, redirect, render_template, request, url_for
from sqlalchemy import or_

from ..api.items import serialize_item
from ..auth.decorators import get_current_user, login_required
from ..extensions import db
from ..models import Category, CategoryField, Item, Location, Movement, User
from ..services.attributes import AttributeValidationError, validate_item_attributes

bp = Blueprint("web_items", __name__)


def _reference_options():
    return {
        "categories": Category.query.filter_by(active=True).order_by(Category.name).all(),
        "locations": Location.query.filter_by(active=True).order_by(Location.name).all(),
        "users": User.query.filter_by(active=True).order_by(User.name).all(),
    }


def _fields_for(category):
    return sorted((field for field in category.fields if field.active), key=lambda field: field.id)


def _form_values(item=None):
    if item is None:
        return {"name": "", "price": "0", "serial_number": "", "manufacturer": "", "description": "",
                "location_id": "", "responsible_id": ""}
    return {key: ("" if getattr(item, key) is None else str(getattr(item, key)))
            for key in ("name", "price", "serial_number", "manufacturer", "description", "location_id", "responsible_id")}


def _parse_form(category, *, existing=None, creating=False):
    values = {}
    name = request.form.get("name", "").strip()
    if not name or len(name) > 160:
        raise ValueError("name es obligatorio y debe tener hasta 160 caracteres")
    values["name"] = name
    try:
        price = Decimal(request.form.get("price", "0"))
    except (InvalidOperation, ValueError):
        raise ValueError("price debe ser un número no negativo")
    if not price.is_finite() or price < 0:
        raise ValueError("price debe ser un número no negativo")
    values["price"] = price
    for key, limit in (("serial_number", 120), ("manufacturer", 120), ("description", None)):
        value = request.form.get(key, "")
        if limit is not None and len(value) > limit:
            raise ValueError(f"{key} debe tener hasta {limit} caracteres")
        values[key] = value or None
    if creating:
        values["category_id"] = category.id
    for key, model in (("location_id", Location), ("responsible_id", User)):
        raw = request.form.get(key, "")
        if not raw:
            values[key] = None
        else:
            try:
                ref_id = int(raw)
            except ValueError:
                raise ValueError(f"{key} no es válido")
            record = db.session.get(model, ref_id)
            if record is None or not record.active:
                raise ValueError(f"{key} no existe o está inactivo")
            values[key] = ref_id

    incoming = {}
    for field in _fields_for(category):
        key = f"attribute:{field.key}"
        if field.type == "boolean":
            incoming[field.key] = key in request.form
        elif key not in request.form:
            continue
        else:
            raw = request.form.get(key, "")
            if raw == "":
                incoming[field.key] = None
            elif field.type == "number":
                try:
                    number = Decimal(raw)
                    if not number.is_finite():
                        raise InvalidOperation
                    incoming[field.key] = int(number) if number == number.to_integral_value() else float(number)
                except (InvalidOperation, ValueError):
                    raise ValueError(f"{field.label} debe ser numérico")
            elif field.type == "date":
                try:
                    incoming[field.key] = date.fromisoformat(raw).isoformat()
                except ValueError:
                    raise ValueError(f"{field.label} debe ser una fecha válida")
            else:
                incoming[field.key] = raw
    values["attributes"] = validate_item_attributes(category, incoming, existing=(existing.attributes or {}) if existing else {})
    return values


def _render_form(*, category, item=None, error=None, status=200, values=None):
    opts = _reference_options()
    submitted_values = {key: request.form.get(key, "") for key in ("name", "price", "serial_number", "manufacturer", "description", "location_id", "responsible_id")}
    return render_template("items/form.html", item=item, category=category, fields=_fields_for(category) if category else [],
                           values=values or (submitted_values if request.method == "POST" else _form_values(item)),
                           attributes=(request.form if request.method == "POST" else (item.attributes or {} if item else {})),
                           error=error, **opts), status


@bp.get("/items")
@login_required
def items_list():
    filters = request.args.to_dict()
    query = Item.query.join(Category)
    kind = request.args.get("kind")
    if kind is not None:
        if kind not in {"mercancia", "enser"}:
            return render_template("items/list.html", error="kind debe ser mercancia o enser", items=[], total=0, pages=[], filters=filters, **_reference_options()), 400
        query = query.filter(Category.kind == kind)
    for key, model in (("category_id", Category), ("location_id", Location)):
        raw = request.args.get(key)
        if raw is not None:
            try:
                value = int(raw)
                if value <= 0:
                    raise ValueError
            except ValueError:
                return render_template("items/list.html", error=f"{key} debe ser un entero positivo", items=[], total=0, pages=[], filters=filters, **_reference_options()), 400
            query = query.filter(getattr(Item, key) == value)
    if "status" in request.args:
        query = query.filter(Item.status == request.args["status"])
    active = request.args.get("active", "true").lower()
    if active not in {"true", "false"}:
        return render_template("items/list.html", error="active debe ser true o false", items=[], total=0, pages=[], filters=filters, **_reference_options()), 400
    query = query.filter(Item.active.is_(active == "true"))
    if "q" in request.args:
        needle = f"%{request.args['q'].strip()}%"
        query = query.filter(or_(Item.name.ilike(needle), Item.serial_number.ilike(needle), Item.manufacturer.ilike(needle)))
    try:
        page = int(request.args.get("page", "1"))
        page_size = int(request.args.get("page_size", "25"))
        if page < 1 or not 1 <= page_size <= 100:
            raise ValueError
    except ValueError:
        return render_template("items/list.html", error="page debe ser positivo y page_size debe estar entre 1 y 100", items=[], total=0, pages=[], filters=filters, **_reference_options()), 400
    total = query.count()
    items = query.order_by(Item.id).offset((page - 1) * page_size).limit(page_size).all()
    base = {k: v for k, v in filters.items() if k != "page" and v != ""}
    pages = [{"page": number, "query": urlencode({**base, "page": number})}
             for number in range(1, max(1, (total + page_size - 1) // page_size) + 1)]
    return render_template("items/list.html", items=items, total=total, page=page, page_size=page_size, pages=pages,
                           filters=filters, error=None, **_reference_options())


@bp.route("/items/new", methods=["GET", "POST"])
@login_required
def item_new():
    raw = request.values.get("category_id", "")
    category = db.session.get(Category, int(raw)) if raw.isdigit() else None
    if raw and (category is None or not category.active):
        return _render_form(category=None, error="Categoría inválida o inactiva", status=400)
    if request.method == "GET":
        return _render_form(category=category)
    if category is None:
        return _render_form(category=None, error="Selecciona una categoría", status=400)
    try:
        values = _parse_form(category, creating=True)
    except (ValueError, AttributeValidationError) as exc:
        return _render_form(category=category, error=str(exc), status=400)
    values.update(stock=0, status="activo" if category.kind == "enser" else None)
    item = Item(**values)
    db.session.add(item)
    db.session.commit()
    return redirect(url_for("web.web_items.item_detail", item_id=item.id), code=303)


@bp.get("/items/<int:item_id>")
@login_required
def item_detail(item_id):
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)
    fields = {field.key: field for field in item.category.fields}
    attribute_rows = [{"label": fields[key].label if key in fields else key, "key": key, "value": value}
                      for key, value in (item.attributes or {}).items()]
    movements = Movement.query.filter_by(item_id=item.id).order_by(Movement.created_at.desc(), Movement.id.desc()).all()
    return render_template("items/detail.html", item=item, attributes=attribute_rows, movements=movements)


@bp.route("/items/<int:item_id>", methods=["POST"])
@login_required
def item_edit(item_id):
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)
    forbidden = {"stock", "status", "category_id", "kind"}.intersection(request.form)
    if forbidden:
        return _render_form(category=item.category, item=item, error=f"No se permite modificar: {', '.join(sorted(forbidden))}", status=400)
    try:
        values = _parse_form(item.category, existing=item)
    except (ValueError, AttributeValidationError) as exc:
        return _render_form(category=item.category, item=item, error=str(exc), status=400)
    for key, value in values.items():
        setattr(item, key, value)
    db.session.commit()
    return redirect(url_for("web.web_items.item_detail", item_id=item.id), code=303)


@bp.get("/items/<int:item_id>/edit")
@login_required
def item_edit_form(item_id):
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)
    return _render_form(category=item.category, item=item)


@bp.post("/items/<int:item_id>/deactivate")
@login_required
def item_deactivate(item_id):
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)
    item.active = False
    db.session.commit()
    return redirect(url_for("web.web_items.item_detail", item_id=item.id), code=303)
