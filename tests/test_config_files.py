from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_compose_uses_postgres_with_persistent_volume_and_healthcheck():
    compose = (ROOT / "docker-compose.yml").read_text()

    assert "image: postgres:16-alpine" in compose
    assert "pgdata:/var/lib/postgresql/data" in compose
    assert "volumes:\n  pgdata:" in compose
    assert "pg_isready" in compose
    assert "condition: service_healthy" in compose


def test_compose_has_no_mysql_or_legacy_links_or_credentials():
    compose = (ROOT / "docker-compose.yml").read_text().lower()

    for obsolete in ("mysql", "contactsdb", "mysql_root_password", "links:"):
        assert obsolete not in compose
    assert "root" not in compose


def test_compose_passes_required_environment_to_web_service():
    compose = (ROOT / "docker-compose.yml").read_text()
    web_service = compose.split("  postgres:", maxsplit=1)[0]

    for variable in (
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_DB",
        "DATABASE_URL",
        "SECRET_KEY",
        "BCRYPT_LOG_ROUNDS",
    ):
        assert f"{variable}: $" in web_service


def test_dockerfile_uses_single_current_python_stage_and_gunicorn():
    dockerfile = (ROOT / "Dockerfile").read_text()

    assert dockerfile.count("FROM ") == 1
    assert "FROM python:3.12-slim" in dockerfile
    assert "alpine:3.20.2" not in dockerfile
    assert "python:3.8" not in dockerfile
    assert "pip install --no-cache-dir -r requirements.txt" in dockerfile
    assert 'CMD ["gunicorn", "-b", "0.0.0.0:5000", "wsgi:app"]' in dockerfile
    assert "debug=True" not in dockerfile


def test_requirements_include_runtime_and_test_dependencies_without_mysqlclient():
    requirements = (ROOT / "requirements.txt").read_text().lower()

    for package in (
        "flask==",
        "flask-sqlalchemy==",
        "sqlalchemy==",
        "psycopg2-binary==",
        "bcrypt==",
        "python-dotenv==",
        "gunicorn==",
        "pytest==",
    ):
        assert package in requirements
    assert "mysqlclient" not in requirements


def test_env_example_has_placeholders_for_all_required_variables():
    env_example = (ROOT / ".env.example").read_text()
    assignments = {
        line.split("=", maxsplit=1)[0]: line.split("=", maxsplit=1)[1]
        for line in env_example.splitlines()
        if line and not line.startswith("#") and "=" in line
    }

    for variable in (
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_DB",
        "DATABASE_URL",
        "SECRET_KEY",
        "BCRYPT_LOG_ROUNDS",
    ):
        assert assignments.get(variable)
    assert "replace_with" in assignments["POSTGRES_PASSWORD"]
    assert "replace_with" in assignments["SECRET_KEY"]


def test_wsgi_exposes_factory_created_app_without_debug_server():
    wsgi = (ROOT / "wsgi.py").read_text()

    assert "from hootsitp import create_app" in wsgi
    assert "app = create_app()" in wsgi
    assert "app.run" not in wsgi
    assert "debug=True" not in wsgi
