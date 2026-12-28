"""Create the drafts table."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "drafts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("subject", sa.String(255), nullable=True),
        sa.Column("email_body", sa.Text(), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column(
            "tone",
            sa.Enum(
                "professional", "friendly", "formal", "concise", "empathetic", "assertive", "apologetic",
                native_enum=False, create_constraint=True, name="draft_tone",
            ),
            nullable=False,
        ),
        sa.Column(
            "length",
            sa.Enum("short", "medium", "long", native_enum=False, create_constraint=True, name="draft_length"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("drafts")
