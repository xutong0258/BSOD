# -*- coding: utf-8 -*-
"""Add timestamps to entity tables

Revision ID: 002
Revises: 001
Create Date: 2025-10-20 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add created_at and updated_at columns to all entity tables"""

    # List of all entity tables
    entity_tables = [
        "entity_types",
        "entity_bsod",
        "entity_module",
        "entity_command",
        "entity_result",
        "entity_clue",
        "entity_context",
        "entity_analysis",
        "entity_root_cause",
        "entity_next_step",
        "entity_solution",
    ]

    # Add timestamp columns to each entity table
    for table_name in entity_tables:
        op.add_column(
            table_name,
            sa.Column("created_at", sa.DateTime(), nullable=True, comment="创建时间"),
        )
        op.add_column(
            table_name,
            sa.Column("updated_at", sa.DateTime(), nullable=True, comment="更新时间"),
        )


def downgrade() -> None:
    """Remove created_at and updated_at columns from all entity tables"""

    # List of all entity tables
    entity_tables = [
        "entity_types",
        "entity_bsod",
        "entity_module",
        "entity_command",
        "entity_result",
        "entity_clue",
        "entity_context",
        "entity_analysis",
        "entity_root_cause",
        "entity_next_step",
        "entity_solution",
    ]

    # Remove timestamp columns from each entity table
    for table_name in entity_tables:
        op.drop_column(table_name, "updated_at")
        op.drop_column(table_name, "created_at")
