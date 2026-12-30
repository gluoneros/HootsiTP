"""Índices para las consultas de GET /api/v1/items (S002-T13, RNF-001).

La lista filtra por ``active`` y ordena por ``id`` con LIMIT/OFFSET, y opcionalmente
busca texto con ILIKE '%...%' sobre name/serial_number/manufacturer. Añade un
índice B-tree compuesto (active, id) en cualquier dialecto y, solo en
PostgreSQL, índices GIN trigram (pg_trgm) para las búsquedas de subcadena.

Revision ID: 0002_item_search
Revises: afe3aaeb5bd9
Create Date: 2026-12-30
"""
from alembic import op

revision = "0002_item_search"
down_revision = "afe3aaeb5bd9"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index("ix_items_active_id", "items", ["active", "id"])
    # SQLite (tests) no tiene pg_trgm; los GIN solo aplican a PostgreSQL.
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
        for column in ("name", "serial_number", "manufacturer"):
            op.create_index(
                f"ix_items_{column}_trgm",
                "items",
                [column],
                postgresql_using="gin",
                postgresql_ops={column: "gin_trgm_ops"},
            )


def downgrade():
    if op.get_bind().dialect.name == "postgresql":
        for column in ("name", "serial_number", "manufacturer"):
            op.drop_index(f"ix_items_{column}_trgm", table_name="items")
    op.drop_index("ix_items_active_id", table_name="items")
