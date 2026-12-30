from urllib.parse import urlencode

from flask import Blueprint, render_template, request

from ..auth.decorators import get_current_user, login_required
from ..services.reports import DashboardFilterError, build_dashboard_context

bp = Blueprint("web_views", __name__)


@bp.app_context_processor
def inject_current_user():
    return {"current_user": get_current_user()}


@bp.get("/")
@login_required
def dashboard():
    filters = request.args.to_dict()
    try:
        context = build_dashboard_context(filters)
    except DashboardFilterError as exc:
        return render_template("dashboard.html", error=str(exc), items=[], total=0, page=1,
                               page_size=25, categories=[], enser_status=[], enser_locations=[],
                               pages=[], filters=filters), 400
    # Pagination links keep every active filter, only changing `page` (CA-3).
    base = {key: value for key, value in filters.items() if key != "page" and value not in (None, "")}
    pages = []
    for page in range(1, max(1, -(-context["total"] // context["page_size"])) + 1):
        pages.append({"page": page, "query": urlencode({**base, "page": page})})
    context["pages"] = pages
    context["filters"] = filters
    return render_template("dashboard.html", **context)


@bp.get("/admin/categories")
@login_required
def admin_categories():
    return "Pendiente: S002-T10"


@bp.get("/admin/locations")
@login_required
def admin_locations():
    return "Pendiente: S002-T11"


@bp.get("/admin/users")
@login_required
def admin_users():
    return "Pendiente: S002-T11"
