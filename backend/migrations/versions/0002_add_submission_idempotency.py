"""add submission idempotency key"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.add_column(
        "submissions",
        sa.Column("idempotency_key", sa.String(length=36), nullable=True),
    )
    op.execute(
        "UPDATE submissions "
        "SET idempotency_key = gen_random_uuid()::text "
        "WHERE idempotency_key IS NULL"
    )
    op.alter_column("submissions", "idempotency_key", nullable=False)
    op.create_unique_constraint(
        "uq_submissions_idempotency_key",
        "submissions",
        ["idempotency_key"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_submissions_idempotency_key",
        "submissions",
        type_="unique",
    )
    op.drop_column("submissions", "idempotency_key")
