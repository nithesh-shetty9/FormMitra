"""add users, session tokens and submission ownership (additive)"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(length=64), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(length=200), nullable=False),
        sa.Column("role", sa.String(length=5), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("role IN ('user','admin')", name="ck_role"),
    )
    op.create_table(
        "auth_tokens",
        sa.Column("token_hash", sa.String(length=64), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_auth_tokens_user_id", "auth_tokens", ["user_id"])
    # Existing rows keep owner_id NULL, so only an admin can see them.
    op.add_column("submissions", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_submissions_owner", "submissions", "users", ["owner_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_submissions_owner_id", "submissions", ["owner_id"])


def downgrade() -> None:
    op.drop_index("ix_submissions_owner_id", "submissions")
    op.drop_constraint("fk_submissions_owner", "submissions", type_="foreignkey")
    op.drop_column("submissions", "owner_id")
    op.drop_table("auth_tokens")
    op.drop_table("users")
