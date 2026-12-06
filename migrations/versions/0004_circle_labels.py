"""add labels and original draw dates to circle history"""

from alembic import op
import sqlalchemy as sa


revision = "0004_circle_labels"
down_revision = "0003_normalize_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "circle_history",
        sa.Column("label", sa.String(length=150), nullable=False, server_default=""),
    )
    op.add_column(
        "circle_history",
        sa.Column("draw_date", sa.String(length=32), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("circle_history", "draw_date")
    op.drop_column("circle_history", "label")
