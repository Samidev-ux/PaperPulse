"""AI summary retry, read alerts and email verification

Revision ID: 0006
Revises: 0005
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("papers") as batch:
        batch.add_column(
            sa.Column("summary_by_ai", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch.add_column(sa.Column("summary_tried_at", sa.DateTime(timezone=True)))
    with op.batch_alter_table("users") as batch:
        batch.add_column(
            sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch.add_column(sa.Column("email_code_hash", sa.String(length=100)))
        batch.add_column(sa.Column("email_code_expires_at", sa.DateTime(timezone=True)))
        batch.add_column(
            sa.Column("email_code_attempts", sa.Integer(), nullable=False, server_default="0")
        )
    with op.batch_alter_table("notifications") as batch:
        batch.add_column(sa.Column("read_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    with op.batch_alter_table("notifications") as batch:
        batch.drop_column("read_at")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("email_code_attempts")
        batch.drop_column("email_code_expires_at")
        batch.drop_column("email_code_hash")
        batch.drop_column("email_verified")
    with op.batch_alter_table("papers") as batch:
        batch.drop_column("summary_tried_at")
        batch.drop_column("summary_by_ai")
