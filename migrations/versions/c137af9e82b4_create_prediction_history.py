"""Store prediction history independently of request metrics."""

import sqlalchemy as sa
from alembic import op

revision = "c137af9e82b4"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prediction_history",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("compound_id", sa.String(128), nullable=False),
        sa.Column("target_id", sa.String(128), nullable=False),
        sa.Column("model_version", sa.String(128), nullable=False),
        sa.Column("score", sa.Double(), nullable=False),
        sa.Column("predicted_label", sa.SmallInteger(), nullable=False),
        sa.Column("threshold", sa.Double(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("compound_id ~ '[^[:space:]]'", name="ck_history_compound"),
        sa.CheckConstraint("target_id ~ '[^[:space:]]'", name="ck_history_target"),
        sa.CheckConstraint("model_version ~ '[^[:space:]]'", name="ck_history_version"),
        sa.CheckConstraint("predicted_label IN (0, 1)", name="ck_history_label"),
        sa.CheckConstraint("score BETWEEN 0 AND 1", name="ck_history_score"),
        sa.CheckConstraint("threshold BETWEEN 0 AND 1", name="ck_history_threshold"),
    )
    op.create_index("ix_history_time_id", "prediction_history", ["created_at", "id"])
    op.create_index("ix_history_compound", "prediction_history", ["compound_id"])
    op.create_index("ix_history_target", "prediction_history", ["target_id"])
    op.create_index("ix_history_version", "prediction_history", ["model_version"])


def downgrade() -> None:
    op.drop_table("prediction_history")
