from flask import Blueprint, abort, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from ..api.categories import serialize_field, validate_field_payload
from ..auth.decorators import get_current_user, roles_required
from ..extensions import db
from ..models import Category, CategoryField

bp = Blueprint("web_admin_categories", __name__)
KINDS = {"mercancia", "enser"}


def _page(*, error=None, status=200, submitted=None):
    categories = Category.query.order_by(Category.id).all()
    field_data = {field.id: serialize_field(field) for category in categories for field in category.fields}
    return render_template("admin/categories.html", categories=categories, error=error,
                           status=status, submitted=submitted or {}, field_data=field_data,
                           current_user=get_current_user()), status


def _bool_form(name):
    value = request.form.get(name)
    if value not in {"true", "false"}:
        raise ValueError(f"{name} debe ser verdadero o falso")
    return value == "true"


def _category_payload(*, creating):
    allowed = {"name", "kind"} if creating else {"name", "active"}
    unknown = set(request.form) - allowed
    if unknown:
        raise ValueError(f"Campo no permitido: {sorted(unknown)[0]}")
    name = request.form.get("name", "").strip()
    if not name or len(name) > 120:
        raise ValueError("El nombre es obligatorio y debe tener hasta 120 caracteres")
    values = {"name": name}
    if creating:
        kind = request.form.get("kind")
        if kind not in KINDS:
            raise ValueError("El tipo debe ser mercancia o enser")
        values["kind"] = kind
    else:
        values["active"] = _bool_form("active")
    return values


def _field_payload(*, creating, field=None):
    allowed = {"key", "label", "type", "required", "options"} if creating else {"label", "required", "options", "active"}
    unknown = set(request.form) - allowed
    if unknown:
        raise ValueError(f"Campo no permitido: {sorted(unknown)[0]}")
    data = {key: request.form[key] for key in ("key", "label", "type") if key in request.form}
    data["required"] = _bool_form("required")
    if not creating:
        data["active"] = _bool_form("active")
    raw_options = request.form.get("options", "")
    if (data.get("type") == "select" if creating else field.type == "select"):
        # The browser uses one option per line; trim whitespace and discard blank lines.
        options = list(dict.fromkeys(line.strip() for line in raw_options.splitlines() if line.strip()))
        data["options"] = options
    elif request.form.get("options", "").strip():
        data["options"] = raw_options
    values, error = validate_field_payload(data, creating=creating)
    if error:
        field_name = error[0].get_json()["error"]["details"].get("field")
        labels = {"key": "La clave debe usar letras minúsculas, números o guion bajo y empezar por letra",
                  "label": "La etiqueta es obligatoria y debe tener hasta 120 caracteres",
                  "type": "El tipo debe ser text, number, date, boolean o select",
                  "required": "Requerido debe ser verdadero o falso",
                  "options": "Las opciones deben ser valores únicos y no vacíos para tipo select",
                  "active": "Activo debe ser verdadero o falso"}
        raise ValueError(labels.get(field_name, "Los datos del campo no son válidos"))
    if "options" in values and values["options"] is not None:
        options = values["options"]
        if (not isinstance(options, list) or not options or
                any(not isinstance(option, str) or not option.strip() for option in options) or
                len(set(options)) != len(options)):
            raise ValueError("Las opciones deben ser valores únicos y no vacíos para tipo select")
    return values


@bp.get("/admin/categories")
@roles_required("admin")
def categories_list():
    return _page()


@bp.post("/admin/categories")
@roles_required("admin")
def category_create():
    try:
        values = _category_payload(creating=True)
    except ValueError as exc:
        return _page(error=str(exc), status=400, submitted=request.form)
    if Category.query.filter_by(name=values["name"]).first():
        return _page(error="Ya existe una categoría con ese nombre", status=409, submitted=request.form)
    db.session.add(Category(**values))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _page(error="Ya existe una categoría con ese nombre", status=409, submitted=request.form)
    return redirect(url_for("web.web_admin_categories.categories_list"), code=303)


@bp.post("/admin/categories/<int:category_id>")
@roles_required("admin")
def category_update(category_id):
    category = db.session.get(Category, category_id)
    if category is None:
        abort(404)
    try:
        values = _category_payload(creating=False)
    except ValueError as exc:
        return _page(error=str(exc), status=400, submitted={**request.form, "category_id": str(category_id)})
    duplicate = Category.query.filter(Category.name == values["name"], Category.id != category_id).first()
    if duplicate:
        return _page(error="Ya existe una categoría con ese nombre", status=409,
                     submitted={**request.form, "category_id": str(category_id)})
    for key, value in values.items():
        setattr(category, key, value)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _page(error="Ya existe una categoría con ese nombre", status=409,
                     submitted={**request.form, "category_id": str(category_id)})
    return redirect(url_for("web.web_admin_categories.categories_list"), code=303)


@bp.post("/admin/categories/<int:category_id>/fields")
@roles_required("admin")
def field_create(category_id):
    category = db.session.get(Category, category_id)
    if category is None:
        abort(404)
    try:
        values = _field_payload(creating=True)
    except ValueError as exc:
        return _page(error=str(exc), status=400, submitted={**request.form, "category_id": str(category_id)})
    if CategoryField.query.filter_by(category_id=category_id, key=values["key"]).first():
        return _page(error="Ya existe un campo con esa clave en esta categoría", status=409,
                     submitted={**request.form, "category_id": str(category_id)})
    db.session.add(CategoryField(category_id=category_id, **values))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _page(error="Ya existe un campo con esa clave en esta categoría", status=409,
                     submitted={**request.form, "category_id": str(category_id)})
    return redirect(url_for("web.web_admin_categories.categories_list"), code=303)


@bp.post("/admin/categories/<int:category_id>/fields/<int:field_id>")
@roles_required("admin")
def field_update(category_id, field_id):
    category = db.session.get(Category, category_id)
    field = db.session.get(CategoryField, field_id)
    if category is None or field is None or field.category_id != category_id:
        abort(404)
    try:
        values = _field_payload(creating=False, field=field)
    except ValueError as exc:
        return _page(error=str(exc), status=400,
                     submitted={**request.form, "category_id": str(category_id), "field_id": str(field_id)})
    for key, value in values.items():
        setattr(field, key, value)
    db.session.commit()
    return redirect(url_for("web.web_admin_categories.categories_list"), code=303)
