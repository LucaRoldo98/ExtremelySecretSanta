"""normalize session state into relational tables"""

from alembic import op
import sqlalchemy as sa

revision = "0003_normalize_sessions"
down_revision = "0002_unique_group_names"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The project has no production SQLite data yet. The old sessions.payload
    # table can therefore be replaced cleanly by the normalized model.
    op.drop_table("sessions")
    op.create_table(
        "sessions",
        sa.Column("chat_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("chat_id"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=True),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=100), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "user_messages",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("command", sa.String(length=100), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("user_id", "command"),
    )
    op.create_table(
        "session_participants",
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.chat_id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("session_id", "user_id"),
    )
    op.create_table(
        "circle_history",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("circle_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.chat_id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "circle_history_participants",
        sa.Column("history_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["history_id"], ["circle_history.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("history_id", "position"),
    )
    op.create_table(
        "current_circle_participants",
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.chat_id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("session_id", "position"),
    )
    op.create_table(
        "confirmations",
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.chat_id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("session_id", "user_id"),
    )
    op.create_table(
        "blocked_pairs",
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("user_a_id", sa.Integer(), nullable=False),
        sa.Column("user_b_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.chat_id"]),
        sa.ForeignKeyConstraint(["user_a_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["user_b_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("session_id", "user_a_id", "user_b_id"),
    )


def downgrade() -> None:
    for table in ("blocked_pairs", "confirmations", "current_circle_participants", "circle_history_participants", "circle_history", "session_participants", "user_messages", "users"):
        op.drop_table(table)
    op.drop_table("sessions")
    op.create_table("sessions", sa.Column("chat_id", sa.Integer(), nullable=False), sa.Column("payload", sa.Text(), nullable=False), sa.PrimaryKeyConstraint("chat_id"))
