"""create secret santa tables"""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("sessions", sa.Column("chat_id", sa.Integer(), nullable=False), sa.Column("payload", sa.Text(), nullable=False), sa.PrimaryKeyConstraint("chat_id"))
    op.create_table("web_groups", sa.Column("id", sa.Integer(), autoincrement=True, nullable=False), sa.Column("title", sa.String(length=100), nullable=False), sa.Column("invite_token_hash", sa.String(length=64), nullable=False), sa.Column("admin_token_hash", sa.String(length=64), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("admin_token_hash"), sa.UniqueConstraint("invite_token_hash"))
    op.create_table("participant_tokens", sa.Column("group_id", sa.Integer(), nullable=False), sa.Column("user_id", sa.Integer(), nullable=False), sa.Column("token_hash", sa.String(length=64), nullable=False), sa.ForeignKeyConstraint(["group_id"], ["web_groups.id"]), sa.PrimaryKeyConstraint("group_id", "user_id"), sa.UniqueConstraint("token_hash"))


def downgrade() -> None:
    op.drop_table("participant_tokens")
    op.drop_table("web_groups")
    op.drop_table("sessions")
