"""prevent duplicate web group names"""

from alembic import op
import sqlalchemy as sa

revision = "0002_unique_group_names"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("uq_web_groups_title_ci", "web_groups", [sa.text("lower(title)")], unique=True)


def downgrade() -> None:
    op.drop_index("uq_web_groups_title_ci", table_name="web_groups")
