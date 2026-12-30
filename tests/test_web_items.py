from datetime import datetime, timezone

from hootsitp.auth.security import hash_password
from hootsitp.models import Category, CategoryField, Item, Location, Movement, User


def make_user(db_session):
    user = User(name="Operador", email="web-items@example.com", password_hash=hash_password("password"), role="operador")
    db_session.add(user)
    db_session.commit()
    return user


def login(client, user):
    with client.session_transaction() as session:
        session["user_id"] = user.id


def test_list_requires_auth_filters_paginates_and_marks_inactive(client, db_session):
    user = make_user(db_session)
    category = Category(name="Laptops list", kind="enser")
    location = Location(name="Bodega list")
    db_session.add_all([category, location])
    db_session.commit()
    db_session.add_all([Item(name=f"Laptop {index}", category_id=category.id, location_id=location.id) for index in range(28)] +
                       [Item(name="Retirado", category_id=category.id, active=False)])
    db_session.commit()
    assert client.get("/items").status_code == 302
    login(client, user)
    first = client.get(f"/items?kind=enser&category_id={category.id}&location_id={location.id}&q=Laptop&page_size=10")
    assert first.status_code == 200
    html = first.get_data(as_text=True)
    assert "Total: 28" in html and "Laptop 0" in html and "page=2" in html and f"category_id={category.id}" in html
    assert "Retirado" not in html
    second = client.get(f"/items?kind=enser&page=2&page_size=10")
    assert "Laptop 10" in second.get_data(as_text=True)
    inactive = client.get("/items?active=false")
    assert "Retirado" in inactive.get_data(as_text=True)
    for url in ("/items?kind=bad", "/items?category_id=no", "/items?page=0", "/items?page_size=101", "/items?active=x"):
        assert client.get(url).status_code == 400, url


def test_create_renders_and_saves_all_dynamic_types_and_required_numeric(client, db_session):
    user = make_user(db_session)
    category = Category(name="Laptop dinámico", kind="enser")
    category.fields.extend([
        CategoryField(key="modelo", label="Modelo", type="text", required=True, active=True),
        CategoryField(key="ram_gb", label="RAM GB", type="number", required=True, active=True),
        CategoryField(key="compra", label="Compra", type="date", required=True, active=True),
        CategoryField(key="disponible", label="Disponible", type="boolean", required=False, active=True),
        CategoryField(key="color", label="Color", type="select", required=True, options=["Azul", "Negro"], active=True),
    ])
    db_session.add(category)
    db_session.commit()
    login(client, user)
    page = client.get(f"/items/new?category_id={category.id}")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    for kind in ('name="attribute:modelo"', 'name="attribute:ram_gb"', 'type="date"', 'name="attribute:disponible"', 'name="attribute:color"'):
        assert kind in html
    data = {"name": "Equipo", "price": "12.50", "serial_number": "S-1", "manufacturer": "Marca", "description": "Nota",
            "attribute:modelo": "X", "attribute:ram_gb": "16", "attribute:compra": "2026-01-02", "attribute:color": "Azul"}
    bad = client.post("/items/new", data={**data, "attribute:ram_gb": "mucho", "category_id": str(category.id)})
    assert bad.status_code == 400 and "numérico" in bad.get_data(as_text=True) and "mucho" in bad.get_data(as_text=True)
    missing = client.post("/items/new", data={k: v for k, v in data.items() if k != "attribute:ram_gb"} | {"category_id": str(category.id)})
    assert missing.status_code == 400 and "ram_gb" in missing.get_data(as_text=True) and "required" in missing.get_data(as_text=True)
    created = client.post("/items/new", data={**data, "category_id": str(category.id)})
    assert created.status_code == 303
    item = Item.query.filter_by(name="Equipo").one()
    assert item.stock == 0 and item.status == "activo"
    assert item.attributes == {"modelo": "X", "ram_gb": 16, "compra": "2026-01-02", "disponible": False, "color": "Azul"}


def test_inactive_dynamic_field_hidden_on_create_visible_on_detail_and_preserved_edit(client, db_session):
    user = make_user(db_session)
    category = Category(name="Históricos", kind="mercancia")
    category.fields.extend([
        CategoryField(key="visible", label="Visible", type="text", active=True),
        CategoryField(key="legacy", label="Campo anterior", type="text", active=False),
    ])
    db_session.add(category)
    db_session.commit()
    item = Item(name="Con dato histórico", category_id=category.id, attributes={"visible": "sí", "legacy": "guardado"})
    db_session.add(item)
    db_session.commit()
    login(client, user)
    new_html = client.get(f"/items/new?category_id={category.id}").get_data(as_text=True)
    assert "Campo anterior" not in new_html and 'name="attribute:legacy"' not in new_html
    detail = client.get(f"/items/{item.id}")
    assert detail.status_code == 200 and "Campo anterior" in detail.get_data(as_text=True) and "guardado" in detail.get_data(as_text=True)
    edit = client.get(f"/items/{item.id}/edit")
    assert edit.status_code == 200 and "Campo anterior" not in edit.get_data(as_text=True)
    update = client.post(f"/items/{item.id}", data={"name": "Actualizado", "price": "0", "attribute:visible": "sí"})
    assert update.status_code == 303
    db_session.refresh(item)
    assert item.attributes["legacy"] == "guardado" and item.stock == 0


def test_detail_missing_and_logical_deactivation_keep_movement_history(client, db_session):
    user = make_user(db_session)
    category = Category(name="Baja lógica", kind="enser")
    db_session.add(category)
    db_session.commit()
    item = Item(name="Mesa", category_id=category.id, status="activo")
    db_session.add(item)
    db_session.commit()
    movement = Movement(item_id=item.id, user_id=user.id, type="in", quantity=2, reason="Recepción", created_at=datetime.now(timezone.utc))
    db_session.add(movement)
    db_session.commit()
    login(client, user)
    assert client.get("/items/999999").status_code == 404
    response = client.post(f"/items/{item.id}/deactivate")
    assert response.status_code == 303
    detail = client.get(f"/items/{item.id}")
    html = detail.get_data(as_text=True)
    assert detail.status_code == 200 and "Artículo inactivo" in html and "Recepción" in html and "Operador" in html
    assert db_session.get(Item, item.id).active is False
    assert Movement.query.filter_by(item_id=item.id).count() == 1
    assert client.get(f"/delete/{item.id}").status_code in (404, 405)


def test_edit_validation_keeps_values_and_does_not_change_stock_or_status(client, db_session):
    user = make_user(db_session)
    category = Category(name="Editar", kind="enser")
    category.fields.append(CategoryField(key="ram_gb", label="RAM", type="number", required=True, active=True))
    db_session.add(category)
    db_session.commit()
    item = Item(name="Inicial", category_id=category.id, stock=5, status="desgastado", attributes={"ram_gb": 8})
    db_session.add(item)
    db_session.commit()
    login(client, user)
    response = client.post(f"/items/{item.id}", data={"name": "Cambio escrito", "price": "0", "attribute:ram_gb": "no"})
    assert response.status_code == 400 and "Cambio escrito" in response.get_data(as_text=True) and "numérico" in response.get_data(as_text=True)
    db_session.refresh(item)
    assert item.name == "Inicial" and item.stock == 5 and item.status == "desgastado"
    response = client.post(f"/items/{item.id}", data={"name": "Cambio", "price": "4", "attribute:ram_gb": "16", "stock": "0"})
    assert response.status_code == 400


def test_edit_form_preserves_checked_boolean_attribute(client, db_session):
    user = make_user(db_session)
    category = Category(name="Booleanos", kind="enser")
    category.fields.append(CategoryField(key="disponible", label="Disponible", type="boolean", active=True))
    db_session.add(category)
    db_session.commit()
    item = Item(name="Con booleano", category_id=category.id, attributes={"disponible": True})
    db_session.add(item)
    db_session.commit()
    login(client, user)
    html = client.get(f"/items/{item.id}/edit").get_data(as_text=True)
    assert 'name="attribute:disponible" value="true" checked' in html
    response = client.post(f"/items/{item.id}", data={"name": "Con booleano", "price": "0", "attribute:disponible": "true"})
    assert response.status_code == 303
    db_session.refresh(item)
    assert item.attributes["disponible"] is True
