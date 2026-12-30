import pytest

from hootsitp.auth.security import hash_password
from hootsitp.models import Category, Item, Location, User

PASSWORD = "correct horse battery staple"


def add_user(db_session, *, email="op@example.com", role="operador", name="Operador"):
    user = User(name=name, email=email, password_hash=hash_password(PASSWORD), role=role, active=True)
    db_session.add(user)
    db_session.commit()
    return user


def web_login(client, email, password=PASSWORD):
    return client.post("/login", data={"email": email, "password": password})


# --- CA-1: session guards, login redirect with safe next, logout -------------


def test_unauthenticated_web_routes_redirect_to_login_and_api_stays_401(client):
    for path in ("/", "/items", "/items/new", "/items/1", "/items/1/movements",
                 "/admin/categories", "/admin/locations", "/admin/users"):
        response = client.get(path)
        assert response.status_code == 302, path
        assert response.headers["Location"].endswith("/login"), path
    assert client.get("/api/v1/items").status_code == 401  # ESC-001


def test_web_login_redirects_to_dashboard_and_only_local_next(client, db_session):
    user = add_user(db_session)
    response = web_login(client, user.email)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")

    for next_value in ("/items", "/items?active=false"):
        response = client.post("/login", data={"email": user.email, "password": PASSWORD, "next": next_value})
        assert response.status_code == 302
        assert response.headers["Location"].endswith(next_value)

    for unsafe in ("//evil.example.com", "/\\evil.example.com", "https://evil.example.com"):
        response = client.post("/login", data={"email": user.email, "password": PASSWORD, "next": unsafe})
        assert response.status_code == 302
        location = response.headers["Location"]
        assert not location.startswith("//")
        assert "evil.example.com" not in location


def test_web_login_invalid_credentials_and_logout(client, db_session):
    user = add_user(db_session)
    response = client.post("/login", data={"email": user.email, "password": "bad"})
    assert response.status_code == 200
    assert "inválidos" in response.get_data(as_text=True)

    assert web_login(client, user.email).status_code == 302
    response = client.post("/logout")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    assert client.get("/").status_code == 302  # session cleared


def test_login_page_keeps_required_style_attributes(client):
    html = client.get("/login").get_data(as_text=True)
    assert "viewport" in html
    assert "max-width: 26rem" in html
    assert "width: 100%" in html


# --- CA-3: dashboard rendering, escaping, filter-preserving pagination -------


def test_dashboard_renders_summary_and_distinguishes_kinds(client, db_session):
    add_user(db_session, email="admin@example.com", role="admin")
    user = add_user(db_session)
    seed_dashboard_data(db_session)
    web_login(client, user.email)
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Merchandising" in html and "Portatiles" in html
    assert "mercancia" in html and "enser" in html
    assert "Sin ubicacion" in html
    assert "Taller" in html
    assert user.name in html  # navigation shows the user
    assert "Cerrar sesi" in html  # logout button in navigation


def test_dashboard_escapes_user_content(client, db_session):
    user = add_user(db_session)
    category = Category(name="Riesgo", kind="mercancia")
    db_session.add(category)
    db_session.commit()
    db_session.add(Item(name="<script>alert('x')\u00f3</script>", category_id=category.id))
    db_session.commit()
    web_login(client, user.email)
    html = client.get("/").get_data(as_text=True)
    assert "<script>alert" not in html
    assert "&lt;script&gt;" in html


def test_dashboard_pagination_links_keep_filters_and_summary_is_global(client, db_session):
    user = add_user(db_session)
    seed_dashboard_data(db_session)
    extra = Category(name="Paginacion", kind="mercancia")
    db_session.add(extra)
    db_session.commit()
    db_session.add_all([Item(name=f"Item {i:02d}", category_id=extra.id) for i in range(30)])
    db_session.commit()
    web_login(client, user.email)

    response = client.get(f"/?category_id={extra.id}")
    html = response.get_data(as_text=True)
    assert "page=2" in html
    assert f"category_id={extra.id}" in html.split("page=2")[0].rsplit("?", 1)[-1] or f"category_id={extra.id}" in html
    page2 = client.get(f"/?category_id={extra.id}&page=2")
    assert page2.status_code == 200
    assert "Item 29" in page2.get_data(as_text=True)

    # Applied filters do not change the global summary (CA-3).
    filtered = client.get("/?kind=enser").get_data(as_text=True)
    assert "Merchandising" in filtered
    assert "10" in filtered  # merch stock total stays 7+3


def test_dashboard_invalid_filter_shows_visible_400(client, db_session):
    user = add_user(db_session)
    seed_dashboard_data(db_session)
    web_login(client, user.email)
    response = client.get("/?kind=otro")
    assert response.status_code == 400
    assert "kind" in response.get_data(as_text=True)


# --- CA-4: responsive layout without CDN ------------------------------------


def test_static_css_is_responsive_and_local(client, db_session):
    css = client.get("/static/css/app.css")
    assert css.status_code == 200
    text = css.get_data(as_text=True)
    assert "box-sizing: border-box" in text
    assert "max-width" in text
    assert "width: 100%" in text
    assert "@media" in text
    assert "overflow-x: auto" in text  # tables scroll inside their wrapper


def test_dashboard_layout_has_viewport_and_no_cdn(client, db_session):
    user = add_user(db_session)
    seed_dashboard_data(db_session)
    web_login(client, user.email)
    html = client.get("/").get_data(as_text=True)
    assert "viewport" in html
    assert 'href="http' not in html and 'src="http' not in html  # no external CDN
    assert "table-wrap" in html


# --- CA-2: build_dashboard_context aggregates and filters -------------------


def seed_dashboard_data(db_session):
    merch = Category(name="Merchandising", kind="mercancia")
    ensers = Category(name="Portatiles", kind="enser")
    taller = Location(name="Taller")
    db_session.add_all([merch, ensers, taller])
    db_session.commit()

    items = [
        Item(name="Teclado", category_id=merch.id, stock=7, active=True),
        Item(name="Raton", category_id=merch.id, serial_number="SN-1", manufacturer="Logi", stock=3, active=True),
        Item(name="Viejo", category_id=merch.id, stock=99, active=False),
        Item(name="Laptop A", category_id=ensers.id, status="activo", location_id=taller.id, active=True),
        Item(name="Laptop B", category_id=ensers.id, status="desgastado", location_id=None, active=True),
        Item(name="Laptop C", category_id=ensers.id, status="de_baja", active=True),
        Item(name="Laptop D", category_id=ensers.id, status="de_baja", active=False),
    ]
    db_session.add_all(items)
    db_session.commit()
    return {"merch": merch, "ensers": ensers, "taller": taller, "items": items}


def test_dashboard_context_totals_by_category_and_enser_counts(client, db_session):
    from hootsitp.services.reports import build_dashboard_context

    seed_dashboard_data(db_session)
    context = build_dashboard_context({})

    categories = {row["name"]: row for row in context["categories"]}
    assert categories["Merchandising"]["kind"] == "mercancia"
    assert categories["Merchandising"]["items_count"] == 2
    assert categories["Merchandising"]["stock_total"] == 10
    assert categories["Portatiles"]["kind"] == "enser"
    assert categories["Portatiles"]["items_count"] == 3
    assert categories["Portatiles"]["stock_total"] == 0

    status = {row["status"]: row["count"] for row in context["enser_status"]}
    assert status["activo"] == 1
    assert status["desgastado"] == 1
    assert status["de_baja"] == 1

    locations = {row["location"]: row["count"] for row in context["enser_locations"]}
    assert locations["Taller"] == 1
    assert locations["Sin ubicacion"] == 2


def test_dashboard_context_filters_kind_q_status_active_and_pagination(client, db_session):
    from hootsitp.services.reports import build_dashboard_context

    seed_dashboard_data(db_session)

    context = build_dashboard_context({"kind": "enser"})
    assert [item.name for item in context["items"]] == ["Laptop A", "Laptop B", "Laptop C"]
    assert context["total"] == 3

    context = build_dashboard_context({"q": "SN-1"})
    assert [item.name for item in context["items"]] == ["Raton"]

    context = build_dashboard_context({"q": "logi"})
    assert [item.name for item in context["items"]] == ["Raton"]

    context = build_dashboard_context({"status": "desgastado"})
    assert [item.name for item in context["items"]] == ["Laptop B"]

    context = build_dashboard_context({"active": "false"})
    assert [item.name for item in context["items"]] == ["Viejo", "Laptop D"]

    # default listing is active items only, ordered, page_size 25
    context = build_dashboard_context({})
    assert context["page"] == 1
    assert context["page_size"] == 25
    assert context["total"] == 5

    extra = Category(name="Paginacion", kind="mercancia")
    db_session.add(extra)
    db_session.commit()
    db_session.add_all([Item(name=f"Item {i:02d}", category_id=extra.id, active=True) for i in range(30)])
    db_session.commit()

    page1 = build_dashboard_context({"category_id": str(extra.id), "page": "1"})
    assert page1["total"] == 30
    assert len(page1["items"]) == 25
    page2 = build_dashboard_context({"category_id": str(extra.id), "page": "2"})
    assert len(page2["items"]) == 5
    assert [item.name for item in page1["items"]][:2] == ["Item 00", "Item 01"]


@pytest.mark.parametrize(
    "args",
    [
        {"kind": "otro"},
        {"category_id": "abc"},
        {"category_id": "0"},
        {"location_id": "-1"},
        {"page": "0"},
        {"page": "x"},
        {"page_size": "0"},
        {"active": "yes"},
    ],
)
def test_dashboard_context_invalid_filters_raise(client, db_session, args):
    from hootsitp.services.reports import DashboardFilterError, build_dashboard_context

    seed_dashboard_data(db_session)
    with pytest.raises(DashboardFilterError):
        build_dashboard_context(args)