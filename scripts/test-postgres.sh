#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONTAINER_NAME="hootsitp-test-pg-$$"
IMAGE="${POSTGRES_TEST_IMAGE:-postgres:16-alpine}"

cleanup() {
  docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
}
trap cleanup EXIT

if ! command -v docker >/dev/null 2>&1; then
  echo "Error: se requiere docker para levantar PostgreSQL de pruebas." >&2
  exit 2
fi

if ! docker info >/dev/null 2>&1; then
  echo "Error: el daemon de Docker no está disponible." >&2
  exit 2
fi

if [[ -n "${POSTGRES_TEST_PORT:-}" ]]; then
  PORT="$POSTGRES_TEST_PORT"
else
  PORT="$(python3 - <<'PY'
import socket

s = socket.socket()
s.bind(("127.0.0.1", 0))
print(s.getsockname()[1])
s.close()
PY
)"
fi

# Las credenciales son efímeras y solo viven mientras dura la suite.
docker run -d --name "$CONTAINER_NAME" \
  -e POSTGRES_USER=test \
  -e POSTGRES_PASSWORD=test \
  -e POSTGRES_DB=test \
  -p "127.0.0.1:${PORT}:5432" \
  "$IMAGE" >/dev/null

ready=0
for _ in $(seq 1 60); do
  if docker exec "$CONTAINER_NAME" pg_isready -U test -d test >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 0.5
done

if [[ "$ready" != "1" ]]; then
  echo "Error: PostgreSQL de pruebas no quedó listo a tiempo." >&2
  docker logs "$CONTAINER_NAME" >&2 || true
  exit 2
fi

export TEST_DATABASE_URL="postgresql+psycopg2://test:test@127.0.0.1:${PORT}/test"
cd "$ROOT_DIR"
python3 -m pytest -q "$@"
