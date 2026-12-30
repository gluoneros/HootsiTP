"""Pruebas del script de carga S002-T13 sin necesidad de base de datos."""
import importlib.util
from pathlib import Path

import pytest

from hootsitp import create_app, db

ROOT = Path(__file__).resolve().parents[1]


def _load_script():
    spec = importlib.util.spec_from_file_location(
        "load_test_items", ROOT / "scripts" / "load_test_items.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def script():
    return _load_script()


def test_percentile_uses_nearest_rank_on_sorted_sample(script):
    ordered = list(range(1, 101))

    assert script.percentile(ordered, 50) == 50
    assert script.percentile(ordered, 95) == 95
    assert script.percentile([5.0], 95) == 5.0


def test_percentile_rejects_empty_sample(script):
    with pytest.raises(ValueError):
        script.percentile([], 95)


def test_decide_exit_code_only_passes_below_threshold(script):
    assert script.decide_exit_code(499.9, 500) == 0
    assert script.decide_exit_code(500, 500) == 1
    assert script.decide_exit_code(501, 500) == 1


def test_main_requires_base_url(script):
    with pytest.raises(SystemExit) as excinfo:
        script.main([])

    assert excinfo.value.code == 2


@pytest.mark.parametrize(
    "extra",
    [
        ["--items", "0"],
        ["--users", "0"],
        ["--requests", "0"],
        ["--threads", "0"],
        ["--max-p95-ms", "0"],
        ["--max-p95-ms", "-5"],
    ],
)
def test_main_rejects_non_positive_counts_and_threshold(script, extra, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    assert script.main(["--base-url", "http://127.0.0.1:5000", *extra]) == 2


@pytest.mark.parametrize("bad_url", ["ftp://example.test", "not-a-url", "http://"])
def test_main_rejects_invalid_base_url(script, monkeypatch, bad_url):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    assert script.main(["--base-url", bad_url, "--skip-seed"]) == 2


def test_main_requires_database_url_when_seeding(script, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    assert script.main(["--base-url", "http://127.0.0.1:5000"]) == 2


def _app_for_migrations(tmp_path):
    return create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'load.sqlite'}",
            "SECRET_KEY": "test-only",
        }
    )


def test_search_index_migration_upgrades_and_downgrades_on_sqlite(tmp_path):
    app = _app_for_migrations(tmp_path)
    runner = app.test_cli_runner()

    assert runner.invoke(args=["db", "upgrade"]).exit_code == 0
    with app.app_context():
        from sqlalchemy import inspect

        indexes = {i["name"] for i in inspect(db.engine).get_indexes("items")}
        assert "ix_items_active_id" in indexes
        # SQLite no tiene pg_trgm: la migración debe omitir los GIN.
        assert not any(name.endswith("_trgm") for name in indexes)

    downgrade = runner.invoke(args=["db", "downgrade", "afe3aaeb5bd9"])
    assert downgrade.exit_code == 0, downgrade.output
    with app.app_context():
        from sqlalchemy import inspect

        indexes = {i["name"] for i in inspect(db.engine).get_indexes("items")}
        assert "ix_items_active_id" not in indexes


def test_load_test_script_is_executable_and_syntax_valid():
    path = ROOT / "scripts" / "load_test_items.py"
    import os
    import subprocess

    assert os.access(path, os.X_OK)
    result = subprocess.run(["python3", "-m", "py_compile", str(path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
