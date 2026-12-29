import ast
import importlib.util
from pathlib import Path

import pytest
from flask import Flask

import hootsitp.extensions as extensions
from hootsitp.models import Category, Item

ROOT = Path(__file__).resolve().parents[1]


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_wrapper(path: Path, name: str, monkeypatch):
    monkeypatch.setenv("TESTING", "1")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("SECRET_KEY", "test-only")
    return _load_module(path, name)


def _main_guard_calls(tree: ast.AST, attr: str):
    calls = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.If) or not _is_main_guard(node.test):
            continue
        for child in ast.walk(node):
            if (
                isinstance(child, ast.Call)
                and isinstance(child.func, ast.Attribute)
                and child.func.attr == attr
            ):
                calls.append(child)
    return calls


def _is_main_guard(test: ast.expr) -> bool:
    return (
        isinstance(test, ast.Compare)
        and isinstance(test.left, ast.Name)
        and test.left.id == "__name__"
        and len(test.comparators) == 1
        and isinstance(test.comparators[0], ast.Constant)
        and test.comparators[0].value == "__main__"
    )


@pytest.mark.parametrize("filename", ["app.py", "index.py"])
def test_get_delete_routes_404_and_do_not_modify_database(filename, monkeypatch):
    module = _load_wrapper(ROOT / filename, f"wrapper_{filename[:-3]}", monkeypatch)
    app = module.app

    with app.app_context():
        extensions.db.create_all()
        category = Category(name="Laptops", kind="enser")
        item = Item(category=category, name="Equipo", price=10)
        extensions.db.session.add_all([category, item])
        extensions.db.session.commit()
        item_id = item.id

    client = app.test_client()
    for url in (f"/delete/{item_id}", f"/api/v1/items/{item_id}/delete"):
        response = client.get(url)
        assert response.status_code in (404, 405)

    with app.app_context():
        stored = extensions.db.session.get(Item, item_id)
        assert stored is not None
        assert stored.name == "Equipo"
        extensions.db.session.remove()
        extensions.db.drop_all()


def test_legacy_db_module_reexports_single_instance():
    import hootsitp
    import utils.db as legacy_db

    assert legacy_db.db is extensions.db
    assert hootsitp.db is extensions.db


def test_legacy_inventory_model_is_not_duplicated():
    import models.inventorys as legacy_models

    assert not hasattr(legacy_models, "Inventory")
    assert legacy_models.Item is Item
    source = (ROOT / "models" / "inventorys.py").read_text()
    assert "class Inventory" not in source


@pytest.mark.parametrize("filename", ["app.py", "index.py"])
def test_entrypoints_are_thin_factory_wrappers(filename, monkeypatch):
    path = ROOT / filename
    source = path.read_text()
    tree = ast.parse(source)

    assert "create_all" not in source
    assert "SQLAlchemy(" not in source
    imports_factory = any(
        isinstance(node, ast.ImportFrom)
        and node.module == "hootsitp"
        and any(alias.name == "create_app" for alias in node.names)
        for node in ast.walk(tree)
    )
    assert imports_factory

    main_calls = _main_guard_calls(tree, "run")
    assert main_calls
    for call in main_calls:
        kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
        assert kwargs["host"] == "0.0.0.0"
        assert kwargs["debug"] is False

    any_run_calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "run"
    ]
    assert len(any_run_calls) == len(main_calls)

    module = _load_wrapper(path, f"checked_{filename[:-3]}", monkeypatch)
    assert isinstance(module.app, Flask)
    assert module.app.extensions["sqlalchemy"] is extensions.db
    assert module.app.test_client().get("/health").status_code == 200


def test_routes_module_has_no_commented_physical_delete_routes():
    source = (ROOT / "routes" / "routes.py").read_text()

    assert "delete" not in source.lower()
    assert "'''" not in source
    assert '"""' not in source
    assert "#@" not in source
