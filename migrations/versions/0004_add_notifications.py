"""add notification preferences and notifications

Revision ID: 0004
Revises: 0003
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "notification_preferences",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("category_ids", sa.JSON(), nullable=False),
        sa.Column("keywords", sa.JSON(), nullable=False),
        sa.Column("email_enabled", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("paper_id", sa.Integer(), sa.ForeignKey("papers.id")),
        sa.Column("message", sa.String(length=700), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("email_pending", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("user_id", "paper_id"),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    with op.batch_alter_table("papers") as batch:
        batch.add_column(sa.Column("alerts_checked_at", sa.DateTime(timezone=True)))
    # Papers already stored are not news: without this, the first run would alert on all of them.
    op.execute("UPDATE papers SET alerts_checked_at = fetched_at")


def downgrade() -> None:
    with op.batch_alter_table("papers") as batch:
        batch.drop_column("alerts_checked_at")
    op.drop_table("notifications")
    op.drop_table("notification_preferences")
