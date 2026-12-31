"""create submissions table"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    optional = [("gender", 10), ("phone_number", 10), ("email", 254), ("address", 500),
                ("city", 80), ("state", 80), ("pin_code", 6), ("occupation", 100)]
    op.create_table(
        "submissions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("original_language", sa.String(2), nullable=False),
        sa.Column("original_transcription", sa.Text, nullable=False),
        sa.Column("english_translation", sa.Text, nullable=False),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("date_of_birth", sa.Date),
        *[sa.Column(name, sa.String(size)) for name, size in optional],
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("original_language IN ('kn','te','ta','ml')", name="ck_language"),
        sa.CheckConstraint("gender IS NULL OR gender IN ('Male','Female','Other')", name="ck_gender"),
        sa.CheckConstraint("phone_number IS NULL OR phone_number ~ '^[6-9][0-9]{9}$'", name="ck_phone"),
        sa.CheckConstraint("pin_code IS NULL OR pin_code ~ '^[1-9][0-9]{5}$'", name="ck_pin"),
        sa.CheckConstraint("length(trim(full_name)) > 0", name="ck_name"),
    )


def downgrade() -> None:
    op.drop_table("submissions")
