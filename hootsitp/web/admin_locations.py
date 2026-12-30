from flask import Blueprint, abort, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import get_current_user, roles_required
from ..extensions import db
from ..models import Location

bp = Blueprint("web_admin_locations", __name__)


def _page(*, error=None, status=200, submitted=None):
    locations = Location.query.order_by(Location.id).all()
    return render_template("admin/locations.html", locations=locations, error=error,
                           status=status, submitted=submitted or {},
                           current_user=get_current_user()), status


def _bool_form(name):
    value = request.form.get(name)
    if value not in {"true", "false"}:
        raise ValueError(f"Activo debe ser verdadero o falso")
    return value == "true"


def _location_payload(*, creating):
    allowed = {"name", "area", "description"} if creating else {"name", "area", "description", "active"}
    unknown = set(request.form) - allowed
    if unknown:
        raise ValueError(f"Campo no permitido: {sorted(unknown)[0]}")
    name = request.form.get("name", "").strip()
    if not name or len(name) > 120:
        raise ValueError("El nombre es obligatorio y debe tener hasta 120 caracteres")
    area = request.form.get("area", "").strip()
    if len(area) > 120:
        raise ValueError("El área debe tener hasta 120 caracteres")
    description = request.form.get("description", "")
    values = {"name": name, "area": area, "description": description}
    if not creating:
        values["active"] = _bool_form("active")
    return values


@bp.get("/admin/locations")
@roles_required("admin")
def locations_list():
    return _page()


@bp.post("/admin/locations")
@roles_required("admin")
def location_create():
    try:
        values = _location_payload(creating=True)
    except ValueError as exc:
        return _page(error=str(exc), status=400, submitted=request.form)
    if Location.query.filter_by(name=values["name"]).first():
        return _page(error="Ya existe una ubicación con ese nombre", status=409, submitted=request.form)
    db.session.add(Location(**values))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _page(error="Ya existe una ubicación con ese nombre", status=409, submitted=request.form)
    return redirect(url_for("web.web_admin_locations.locations_list"), code=303)


@bp.post("/admin/locations/<int:location_id>")
@roles_required("admin")
def location_update(location_id):
    location = db.session.get(Location, location_id)
    if location is None:
        abort(404)
    try:
        values = _location_payload(creating=False)
    except ValueError as exc:
        return _page(error=str(exc), status=400,
                     submitted={**request.form, "location_id": str(location_id)})
    duplicate = Location.query.filter(Location.name == values["name"], Location.id != location_id).first()
    if duplicate:
        return _page(error="Ya existe una ubicación con ese nombre", status=409,
                     submitted={**request.form, "location_id": str(location_id)})
    for key, value in values.items():
        setattr(location, key, value)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _page(error="Ya existe una ubicación con ese nombre", status=409,
                     submitted={**request.form, "location_id": str(location_id)})
    return redirect(url_for("web.web_admin_locations.locations_list"), code=303)
