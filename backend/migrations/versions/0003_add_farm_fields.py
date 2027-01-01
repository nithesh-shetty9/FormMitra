"""add farm form fields (additive, nullable)"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.add_column("submissions", sa.Column("land_area_acres", sa.Numeric(9, 3), nullable=True))
    op.add_column("submissions", sa.Column("crop", sa.String(length=80), nullable=True))
    op.add_column("submissions", sa.Column("survey_number", sa.String(length=40), nullable=True))


def downgrade() -> None:
    op.drop_column("submissions", "survey_number")
    op.drop_column("submissions", "crop")
    op.drop_column("submissions", "land_area_acres")
