"""Login lockout and room for encrypted API keys

Revision ID: 0007
Revises: 0006
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.add_column(
            sa.Column("login_attempts", sa.Integer(), nullable=False, server_default="0")
        )
        batch.add_column(sa.Column("locked_until", sa.DateTime(timezone=True)))
    with op.batch_alter_table("sources") as batch:
        batch.alter_column("api_key", existing_type=sa.String(200), type_=sa.String(500))


def downgrade() -> None:
    with op.batch_alter_table("sources") as batch:
        batch.alter_column("api_key", existing_type=sa.String(500), type_=sa.String(200))
    with op.batch_alter_table("users") as batch:
        batch.drop_column("locked_until")
        batch.drop_column("login_attempts")
