from datetime import datetime, timezone

import pytest

from hootsitp.auth.security import hash_password
from hootsitp.models import Category, Item, Location, Movement, User


@pytest.fixture
def setup_movements(db_session):
    operator = User(name="Operador web", email="web-mov-op@example.com", password_hash=hash_password("password"), role="operador")
    admin = User(name="Admin web", email="web-mov-admin@example.com", password_hash=hash_password("password"), role="admin")
    mercancia = Category(name="Mercancía web", kind="mercancia")
    enser_category = Category(name="Enser web", kind="enser")
    bodega = Location(name="Bodega Central")
    taller = Location(name="Taller")
    db_session.add_all([operator, admin, mercancia, enser_category, bodega, taller])
    db_session.flush()
    product = Item(name="Cable web", category_id=mercancia.id, location_id=bodega.id, stock=0)
    asset = Item(name="Silla web", category_id=enser_category.id, location_id=bodega.id,
                 responsible_id=operator.id, status="activo")
    db_session.add_all([product, asset])
    db_session.commit()
    return operator, admin, product, asset, bodega, taller


def login(client, user):
    with client.session_transaction() as session:
        session["user_id"] = user.id


def test_get_requires_login_missing_item_and_adapted_forms(client, setup_movements):
    operator, _, product, asset, bodega, _ = setup_movements
    assert client.get(f"/items/{product.id}/movements").status_code == 302
    login(client, operator)
    assert client.get("/items/99999/movements").status_code == 404
    merchandise_page = client.get(f"/items/{product.id}/movements")
    assert merchandise_page.status_code == 200
    html = merchandise_page.get_data(as_text=True)
    assert 'name="type"' in html and 'name="quantity"' in html and 'name="reason"' in html
    assert "Bodega Central" in html
    enser_page = client.get(f"/items/{asset.id}/movements")
    html = enser_page.get_data(as_text=True)
    assert 'name="event"' in html and 'name="status"' in html and 'name="responsible_id"' in html
    assert "Operador web" in html


@pytest.mark.parametrize("role_key", ["operator", "admin"])
def test_merchandise_in_out_history_for_both_roles(client, db_session, setup_movements, role_key):
    operator, admin, product, _, bodega, _ = setup_movements
    login(client, operator if role_key == "operator" else admin)
    for move_type, quantity, reason in (("in", "10", "Recepción"), ("out", "4", "Entrega")):
        response = client.post(f"/items/{product.id}/movements", data={
            "type": move_type, "quantity": quantity, "reason": reason, "location_id": str(bodega.id),
        })
        assert response.status_code == 303
    db_session.refresh(product)
    assert product.stock == 6
    html = client.get(f"/items/{product.id}/movements").get_data(as_text=True)
    assert "Recepción" in html and "Entrega" in html and ">in<" in html and ">out<" in html
    assert "web" in html and "Bodega Central" in html
    rows = Movement.query.filter_by(item_id=product.id).order_by(Movement.created_at, Movement.id).all()
    assert [row.type for row in rows] == ["in", "out"]
    assert all(row.user_id == (operator if role_key == "operator" else admin).id and row.created_at for row in rows)


def test_insufficient_stock_visible_409_preserves_balance_and_history(client, db_session, setup_movements):
    operator, _, product, _, bodega, _ = setup_movements
    product.stock = 6
    db_session.commit()
    login(client, operator)
    response = client.post(f"/items/{product.id}/movements", data={
        "type": "out", "quantity": "10", "reason": "Entrega", "location_id": str(bodega.id),
    })
    assert response.status_code == 409 and "Stock insuficiente" in response.get_data(as_text=True)
    db_session.refresh(product)
    assert product.stock == 6 and Movement.query.filter_by(item_id=product.id).count() == 0


@pytest.mark.parametrize("data,expected", [
    ({"type": "in", "quantity": "abc", "reason": "Compra", "location_id": "1"}, "quantity"),
    ({"type": "in", "quantity": "1", "reason": "  ", "location_id": "1"}, "motivo"),
    ({"type": "in", "quantity": "1", "reason": "Compra", "location_id": "99999"}, "ubicación"),
])
def test_merchandise_validation_errors_are_visible_and_do_not_write(client, db_session, setup_movements, data, expected):
    operator, _, product, _, _, _ = setup_movements
    login(client, operator)
    response = client.post(f"/items/{product.id}/movements", data=data)
    assert response.status_code in (400, 404)
    assert expected.lower() in response.get_data(as_text=True).lower()
    assert product.stock == 0 and Movement.query.filter_by(item_id=product.id).count() == 0


def test_enser_status_reassignment_and_logical_retirement_keep_history(client, db_session, setup_movements):
    operator, _, _, asset, _, workshop = setup_movements
    login(client, operator)
    changed = client.post(f"/items/{asset.id}/movements", data={
        "event": "estado", "status": "desgastado", "location_id": str(workshop.id),
        "reason": "Falla de bisagra",
    })
    assert changed.status_code == 303
    db_session.refresh(asset)
    assert asset.status == "desgastado" and asset.location_id == workshop.id
    reassigned = client.post(f"/items/{asset.id}/movements", data={
        "event": "reasignacion", "responsible_id": str(operator.id), "reason": "Cambio de responsable",
    })
    assert reassigned.status_code == 303
    retired = client.post(f"/items/{asset.id}/movements", data={"event": "baja", "reason": "Fin de vida útil"})
    assert retired.status_code == 303
    db_session.refresh(asset)
    assert asset.status == "de_baja" and not asset.active
    assert Movement.query.filter_by(item_id=asset.id).count() == 3
    page = client.get(f"/items/{asset.id}/movements").get_data(as_text=True)
    for text in ("Falla de bisagra", "desgastado", "Cambio de responsable", "reasignacion", "Fin de vida útil", "baja"):
        assert text in page
    assert "El artículo está dado de baja" in page


@pytest.mark.parametrize("data,code,expected", [
    ({"event": "estado", "reason": "Cambio"}, 400, "estado"),
    ({"event": "reasignacion", "reason": "Cambio"}, 400, "requiere"),
    ({"event": "estado", "status": "desgastado", "location_id": "99999", "reason": "Cambio"}, 404, "ubicación"),
    ({"event": "estado", "status": "desgastado", "reason": " "}, 400, "motivo"),
])
def test_enser_errors_render_without_creating_movement(client, db_session, setup_movements, data, code, expected):
    operator, _, _, asset, _, _ = setup_movements
    login(client, operator)
    response = client.post(f"/items/{asset.id}/movements", data=data)
    assert response.status_code == code and expected.lower() in response.get_data(as_text=True).lower()
    assert Movement.query.filter_by(item_id=asset.id).count() == 0
    assert asset.status == "activo"


def test_history_is_chronological_and_get_does_not_mutate(client, db_session, setup_movements):
    operator, _, product, _, bodega, _ = setup_movements
    first = Movement(item_id=product.id, user_id=operator.id, location_id=bodega.id,
                     type="in", quantity=1, reason="Primero", created_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
    second = Movement(item_id=product.id, user_id=operator.id, location_id=bodega.id,
                      type="out", quantity=1, reason="Segundo", created_at=datetime(2026, 1, 2, tzinfo=timezone.utc))
    db_session.add_all([first, second])
    db_session.commit()
    login(client, operator)
    count = Movement.query.filter_by(item_id=product.id).count()
    html = client.get(f"/items/{product.id}/movements").get_data(as_text=True)
    assert html.index("Primero") < html.index("Segundo")
    assert Movement.query.filter_by(item_id=product.id).count() == count
    assert client.get(f"/items/{product.id}").status_code == 200
    assert f"/items/{product.id}/movements" in client.get(f"/items/{product.id}").get_data(as_text=True)
