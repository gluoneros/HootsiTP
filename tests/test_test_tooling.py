import os
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_pytest_ini_uses_single_command_and_disables_playwright_plugin():
    text = (ROOT / "pytest.ini").read_text(encoding="utf-8")

    assert "[pytest]" in text
    assert "testpaths = tests" in text
    assert "-p no:playwright" in text


def test_postgres_script_cleans_up_waits_and_runs_full_suite():
    path = ROOT / "scripts" / "test-postgres.sh"
    text = path.read_text(encoding="utf-8")

    for token in (
        "set -euo pipefail",
        "trap cleanup EXIT",
        "postgres:16-alpine",
        "pg_isready",
        "TEST_DATABASE_URL",
        "python3 -m pytest -q",
    ):
        assert token in text, token
    assert os.access(path, os.X_OK)


def test_postgres_script_syntax_is_valid():
    path = ROOT / "scripts" / "test-postgres.sh"
    result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
