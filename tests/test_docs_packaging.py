"""Verificaciones de empaquetado y documentación del ticket S002-T3.

Comprueba los criterios de aceptación: pyproject alineado con requirements,
eliminación de hootsip.dockerfile y README sin referencias obsoletas a MySQL.
"""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _requirement_names():
    names = []
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        names.append(re.split(r"[<>=!~\[ ]", line, maxsplit=1)[0])
    return names


# CA-1: pyproject declara requires-python ">=3.12" y dependencies alineadas
# con requirements.txt (excluyendo pytest), sin ">=3.14" ni lista vacía.
def test_pyproject_declares_python_312_and_runtime_dependencies():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
    project = pyproject["project"]

    assert project["requires-python"] == ">=3.12"

    declared = {name.lower() for name in project["dependencies"]}
    assert declared, "dependencies no puede estar vacía"

    expected = {n.lower() for n in _requirement_names()} - {"pytest"}
    assert declared == expected
    assert "pytest" not in declared


def test_pyproject_has_no_python_314_requirement():
    text = (ROOT / "pyproject.toml").read_text()

    assert '>=3.14' not in text
    assert not re.search(r"dependencies\s*=\s*\[\s*\]", text)


# CA-2: hootsip.dockerfile eliminado y sin referencias en tests ni docs de
# instalación; README sin MYSQL_*/python app.py y con .env, compose,
# migraciones/bootstrap y pruebas.
def test_hootsip_dockerfile_is_removed_and_unreferenced():
    assert not (ROOT / "hootsip.dockerfile").exists()

    for path in sorted((ROOT / "tests").glob("*.py")):
        if path.name == __name__ + ".py":
            continue  # este propio test menciona el nombre para verificar su ausencia
        assert "hootsip.dockerfile" not in path.read_text().lower(), path.name


def test_readme_has_no_obsolete_mysql_or_legacy_startup_references():
    readme = (ROOT / "README.md").read_text()

    assert "MYSQL_" not in readme
    assert "python app.py" not in readme


def test_readme_documents_env_docker_migrations_and_tests():
    readme = (ROOT / "README.md").read_text()

    assert ".env" in readme
    assert "docker compose up --build" in readme
    assert "db upgrade" in readme
    assert "bootstrap-admin" in readme
    assert "python3 -m pytest -q" in readme


# CA-4: ausencia de contradicciones clave (mysqlclient, MYSQL_ROOT_PASSWORD,
# requires-python ">=3.14") en los documentos y empaquetado modificados.
def test_no_key_contradictions_in_packaging_and_docs():
    for name in ("README.md", "pyproject.toml", "docs/arquitectura.md"):
        text = (ROOT / name).read_text().lower()
        assert "mysqlclient" not in text, name
        assert "mysql_root_password" not in text, name
        assert ">=3.14" not in text, name
