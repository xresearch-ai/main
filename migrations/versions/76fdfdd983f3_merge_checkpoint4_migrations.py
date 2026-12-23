"""merge checkpoint4 migrations

Revision ID: 76fdfdd983f3
Revises: 620bf07b31ce, c137af9e82b4
Create Date: 2026-12-22 22:55:21.472202

"""

from collections.abc import Sequence

revision: str = "76fdfdd983f3"
down_revision: str | Sequence[str] | None = ("620bf07b31ce", "c137af9e82b4")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
