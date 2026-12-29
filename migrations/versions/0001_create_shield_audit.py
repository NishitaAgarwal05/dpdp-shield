"""Create privacy-safe shield audit metadata."""

from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "shield_audit",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("request_id", sa.String(length=36), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("policy", sa.String(length=16), nullable=False),
        sa.Column("decision", sa.String(length=16), nullable=False),
        sa.Column("detector_version", sa.String(length=32), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("finding_counts", sa.JSON(), nullable=False),
    )
    op.create_index(
        "ix_shield_audit_request_id",
        "shield_audit",
        ["request_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_shield_audit_request_id", table_name="shield_audit")
    op.drop_table("shield_audit")
