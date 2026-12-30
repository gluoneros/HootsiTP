#!/usr/bin/env python3
"""Prueba de carga de RNF-001: 50.000 artículos, 50 usuarios concurrentes.

Siembra datos de prueba (marcados con el prefijo ``loadtest-``) en la base
indicada por ``DATABASE_URL``, autentica los usuarios por HTTP real y mide la
latencia de ``GET /api/v1/items?page=1&page_size=25`` con hilos concurrentes.

Códigos de salida:
  0  p95_ms < umbral (--max-p95-ms)
  1  p95_ms >= umbral
  2  error de configuración (argumentos, base no disponible, login fallido)

Percentiles: fórmula de rango más cercano (nearest-rank). Con ``n`` latencias
ordenadas de forma ascendente, el percentil ``q`` ocupa la posición
``ceil(q / 100 * n)`` (1-based) de la lista ordenada.
"""
from __future__ import annotations

import argparse
import http.client
import http.cookiejar
import json
import math
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal

# Ejecutable directamente como `python3 scripts/load_test_items.py` sin instalar el paquete.
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))

# Prefijo que identifica todas las filas sembradas por esta prueba; permite
# reejecutar el script de forma aislada eliminando solo lo sembrado antes.
MARKER = "loadtest-"
# Credenciales exclusivas de la prueba; no son secretos de producción.
TEST_PASSWORD = "LoadTest!2026"
ITEMS_PATH = "/api/v1/items?page=1&page_size=25"

_MANUFACTURERS = [f"Fabricante-{i:02d}" for i in range(20)]
_ADJECTIVES = ["Industrial", "Compacto", "Reforzado", "Ligero", "Estándar"]
_NOUNS = ["Válvula", "Motor", "Sensor", "Bomba", "Panel", "Cable", "Junta", "Rueda"]


class ConfigError(Exception):
    """Error de configuración o de entorno: termina la ejecución con exit 2."""


def percentile(sorted_latencies: list[float], q: float) -> float:
    """Percentil ``q`` (0-100) por rango más cercano sobre datos ordenados.

    Posición 1-based ``ceil(q / 100 * n)``; para ``n`` vacío no hay definición.
    """
    n = len(sorted_latencies)
    if n == 0:
        raise ValueError("percentile requires at least one latency sample")
    rank = max(1, math.ceil(q / 100.0 * n))
    return sorted_latencies[rank - 1]


def decide_exit_code(p95_ms: float, max_p95_ms: float) -> int:
    """0 solo si p95 estrictamente menor que el umbral; 1 en caso contrario."""
    return 0 if p95_ms < max_p95_ms else 1


def _seed_rows(session, database_url: str, items_count: int, users_count: int) -> None:
    """Siembra repetible e idempotente: borra filas del marcador y recrea.

    Todo ocurre en la transacción de la sesión: si falla algo, el rollback
    descarta la siembra y las filas anteriores al marcador se conservan.
    """
    import sqlalchemy as sa

    from hootsitp.extensions import db
    from hootsitp.models import Category, Item, Location, User  # noqa: F401
    from hootsitp.auth.security import hash_password

    # Limpieza previa para que reejecuciones no dupliquen datos de prueba.
    session.execute(sa.delete(Item).where(Item.name.like(f"{MARKER}%")))
    session.execute(
        sa.delete(Category).where(Category.name.like(f"{MARKER}%"))
    )
    session.execute(sa.delete(Location).where(Location.name.like(f"{MARKER}%")))
    session.execute(sa.delete(User).where(User.email.like(f"{MARKER}%")))

    categories = [
        {"name": f"{MARKER}Cat-{i:02d}", "kind": "mercancia" if i % 2 else "enser", "active": True}
        for i in range(5)
    ]
    locations = [
        {"name": f"{MARKER}Loc-{i:02d}", "area": f"Area-{i % 3}", "description": None, "active": True}
        for i in range(10)
    ]
    password_hash = hash_password(TEST_PASSWORD)
    users = [
        {
            "name": f"{MARKER}Usuario-{i:02d}",
            "email": f"{MARKER}user{i:02d}@loadtest.invalid",
            "password_hash": password_hash,
            "role": "operador",
            "active": True,
        }
        for i in range(users_count)
    ]

    session.execute(sa.insert(Category), categories)
    session.execute(sa.insert(Location), locations)
    session.execute(sa.insert(User), users)
    category_ids = [
        row[0]
        for row in session.execute(
            sa.select(Category.id).where(Category.name.like(f"{MARKER}%")).order_by(Category.id)
        )
    ]
    location_ids = [
        row[0]
        for row in session.execute(
            sa.select(Location.id).where(Location.name.like(f"{MARKER}%")).order_by(Location.id)
        )
    ]
    user_ids = [
        row[0]
        for row in session.execute(
            sa.select(User.id).where(User.email.like(f"{MARKER}%")).order_by(User.id)
        )
    ]

    # Inserción por lotes para no construir 50.000 dicts en memoria a la vez.
    chunk_size = 2_000
    for start in range(0, items_count, chunk_size):
        rows = []
        for i in range(start, min(start + chunk_size, items_count)):
            category_id = category_ids[i % len(category_ids)]
            rows.append(
                {
                    "category_id": category_id,
                    "location_id": location_ids[i % len(location_ids)],
                    "responsible_id": user_ids[i % len(user_ids)],
                    "name": (
                        f"{MARKER}{_ADJECTIVES[i % len(_ADJECTIVES)]} "
                        f"{_NOUNS[i % len(_NOUNS)]} {i:06d}"
                    ),
                    "price": Decimal(i % 10_000) + Decimal("0.99"),
                    "serial_number": f"SN-{i:08d}",
                    "manufacturer": _MANUFACTURERS[i % len(_MANUFACTURERS)],
                    "description": f"Artículo de prueba {_NOUNS[i % len(_NOUNS)]} número {i}",
                    "attributes": {},
                    "stock": i % 100,
                    "status": "activo" if i % 2 else None,
                    "active": True,
                }
            )
        session.execute(sa.insert(Item), rows)
    session.commit()


def seed_test_data(database_url: str, items_count: int, users_count: int) -> None:
    """Crea el app de siembra y delega en :func:`_seed_rows`."""
    from hootsitp import create_app
    from hootsitp.extensions import db

    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": database_url,
            "SECRET_KEY": "loadtest-only",
        }
    )
    with app.app_context():
        try:
            _seed_rows(db.session, database_url, items_count, users_count)
        except Exception:
            db.session.rollback()
            raise


def _login(base_url: str, email: str, password: str) -> str:
    """Login real vía HTTP; devuelve la cabecera Cookie de la sesión."""
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    payload = json.dumps({"email": email, "password": password}).encode("utf-8")
    request = urllib.request.Request(
        base_url.rstrip("/") + "/api/v1/auth/login",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with opener.open(request, timeout=30) as response:
            if response.status != 200:
                raise ConfigError(f"login failed for {email}: HTTP {response.status}")
    except (urllib.error.URLError, OSError) as exc:
        raise ConfigError(f"login failed for {email}: {exc}") from exc
    return "; ".join(f"{cookie.name}={cookie.value}" for cookie in jar)


def authenticate_users(base_url: str, users_count: int) -> list[tuple[str, str]]:
    """Authenticca los 50 usuarios sembrados; devuelve (email, cookie)."""
    return [
        (f"{MARKER}user{i:02d}@loadtest.invalid", _login(base_url, f"{MARKER}user{i:02d}@loadtest.invalid", TEST_PASSWORD))
        for i in range(users_count)
    ]


_thread_state = threading.local()


def _connection(base_url: str) -> http.client.HTTPConnection:
    parsed = urllib.parse.urlsplit(base_url)
    if getattr(_thread_state, "conn", None) is None:
        _thread_state.conn = http.client.HTTPConnection(parsed.hostname, parsed.port or 80, timeout=30)
    return _thread_state.conn


def _timed_request(base_url: str, cookie: str, path: str) -> float:
    """Una petición GET autenticada; devuelve la latencia en milisegundos."""
    parsed = urllib.parse.urlsplit(base_url)
    prefix = parsed.path.rstrip("/")
    conn = _connection(base_url)
    started = time.perf_counter()
    try:
        conn.request("GET", prefix + path, headers={"Cookie": cookie})
        response = conn.getresponse()
        response.read()
        status = response.status
    except OSError:
        # Reconexión única por hilo ante conexiones rotas entre ráfagas.
        _thread_state.conn = None
        conn = _connection(base_url)
        started = time.perf_counter()
        conn.request("GET", prefix + path, headers={"Cookie": cookie})
        response = conn.getresponse()
        response.read()
        status = response.status
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    if status != 200:
        raise ConfigError(f"request failed: HTTP {status} on {path}")
    return elapsed_ms


def run_load(base_url: str, cookies: list[tuple[str, str]], requests: int, threads: int) -> list[float]:
    """Lanza ``requests`` peticiones repartidas entre ``threads`` hilos."""
    from concurrent.futures import ThreadPoolExecutor

    def task(index: int) -> float:
        cookie = cookies[index % len(cookies)][1]
        return _timed_request(base_url, cookie, ITEMS_PATH)

    with ThreadPoolExecutor(max_workers=threads) as executor:
        return list(executor.map(task, range(requests)))


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", required=True, help="URL base de la API, p. ej. http://127.0.0.1:5000")
    parser.add_argument("--items", type=int, default=50_000)
    parser.add_argument("--users", type=int, default=50)
    parser.add_argument("--requests", type=int, default=1_000)
    parser.add_argument("--threads", type=int, default=50)
    parser.add_argument("--max-p95-ms", type=float, default=500.0)
    parser.add_argument("--database-url", default=os.environ.get("DATABASE_URL"))
    parser.add_argument("--skip-seed", action="store_true", help="no siembra; usa datos ya existentes")
    args = parser.parse_args(argv)

    parsed = urllib.parse.urlsplit(args.base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ConfigError("--base-url must be an http(s) URL with a host")
    for name in ("items", "users", "requests", "threads"):
        if getattr(args, name) <= 0:
            raise ConfigError(f"--{name.replace('_', '-')} must be a positive integer")
    if args.max_p95_ms <= 0:
        raise ConfigError("--max-p95-ms must be positive")
    if not args.skip_seed and not args.database_url:
        raise ConfigError("DATABASE_URL (or --database-url) is required unless --skip-seed")
    return args


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parse_args(argv)
        if not args.skip_seed:
            seed_test_data(args.database_url, args.items, args.users)
        cookies = authenticate_users(args.base_url, args.users)
        latencies = run_load(args.base_url, cookies, args.requests, args.threads)
        ordered = sorted(latencies)
        p50 = percentile(ordered, 50)
        p95 = percentile(ordered, 95)
        max_ms = ordered[-1]
        exit_code = decide_exit_code(p95, args.max_p95_ms)
        print(
            f"n={len(ordered)} p50_ms={p50:.1f} p95_ms={p95:.1f} max_ms={max_ms:.1f} "
            f"max_p95_ms={args.max_p95_ms:.1f} "
            f"{'PASS' if exit_code == 0 else 'FAIL'}"
        )
        return exit_code
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
