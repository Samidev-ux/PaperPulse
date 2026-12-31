"""add ratings, reactions and the reading list

Revision ID: 0003
Revises: 0002
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _owner_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("paper_id", sa.Integer(), sa.ForeignKey("papers.id"), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "ratings",
        *_owner_columns(),
        sa.Column("stars", sa.Integer(), nullable=False),
        sa.Column("review", sa.String(length=500)),
        sa.Column("rated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "paper_id"),
        sa.CheckConstraint("stars BETWEEN 1 AND 5", name="ck_ratings_stars"),
    )
    op.create_index("ix_ratings_paper_id", "ratings", ["paper_id"])
    op.create_table(
        "reactions",
        *_owner_columns(),
        sa.Column(
            "kind",
            sa.Enum("LIKE", "DISLIKE", name="reactionkind", native_enum=False),
            nullable=False,
        ),
        sa.UniqueConstraint("user_id", "paper_id"),
    )
    op.create_index("ix_reactions_paper_id", "reactions", ["paper_id"])
    op.create_table(
        "reading_items",
        *_owner_columns(),
        sa.Column(
            "status",
            sa.Enum("UNREAD", "READING", "DONE", name="readingstatus", native_enum=False),
            nullable=False,
        ),
        sa.Column("saved_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "paper_id"),
    )


def downgrade() -> None:
    op.drop_table("reading_items")
    op.drop_table("reactions")
    op.drop_table("ratings")
