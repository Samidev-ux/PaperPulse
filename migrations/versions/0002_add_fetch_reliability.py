"""add fetch checkpoints, fetch lock and the source circuit breaker

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TRIGGERS = ("ADMIN", "SCHEDULER", "STARTUP")
_OLD_STATUSES = ("RUNNING", "SUCCEEDED", "FAILED")


def _enum(name: str, *values: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False)


def upgrade() -> None:
    op.create_table(
        "fetch_checkpoints",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("sources.id"), nullable=False),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("categories.id"), nullable=False),
        sa.Column("last_successful_at", sa.DateTime(timezone=True)),
        sa.Column("run_started_at", sa.DateTime(timezone=True)),
        sa.Column("next_start_offset", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            _enum("checkpointstatus", "IN_PROGRESS", "INCOMPLETE", "COMPLETE"),
            nullable=False,
        ),
        sa.UniqueConstraint("source_id", "category_id"),
    )
    op.create_table(
        "fetch_lock",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("is_locked", sa.Boolean(), nullable=False),
        sa.Column("locked_by", _enum("fetchtrigger", *_TRIGGERS)),
        sa.Column("owner_token", sa.String(length=32)),
        sa.Column("locked_at", sa.DateTime(timezone=True)),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
    )
    with op.batch_alter_table("sources") as batch:
        batch.add_column(
            sa.Column("consecutive_failures", sa.Integer(), nullable=False, server_default="0")
        )
        batch.add_column(sa.Column("paused_until", sa.DateTime(timezone=True)))
    with op.batch_alter_table("fetch_logs") as batch:  # INTERRUPTED needs a wider column
        batch.alter_column(
            "status",
            existing_type=_enum("fetchstatus", *_OLD_STATUSES),
            type_=_enum("fetchstatus", *_OLD_STATUSES, "INTERRUPTED"),
            existing_nullable=False,
        )


def downgrade() -> None:
    op.execute("UPDATE fetch_logs SET status = 'FAILED' WHERE status = 'INTERRUPTED'")
    with op.batch_alter_table("fetch_logs") as batch:
        batch.alter_column(
            "status",
            existing_type=_enum("fetchstatus", *_OLD_STATUSES, "INTERRUPTED"),
            type_=_enum("fetchstatus", *_OLD_STATUSES),
            existing_nullable=False,
        )
    with op.batch_alter_table("sources") as batch:
        batch.drop_column("paused_until")
        batch.drop_column("consecutive_failures")
    op.drop_table("fetch_lock")
    op.drop_table("fetch_checkpoints")
