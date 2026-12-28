"""Track generation failures and the provider used by saved replies."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("generations", sa.Column("provider", sa.String(20), nullable=True))
    op.execute("UPDATE generations SET provider = 'bedrock' WHERE model_name LIKE 'amazon.%' OR model_name LIKE 'us.amazon.%' OR model_name LIKE 'eu.amazon.%' OR model_name LIKE 'apac.amazon.%'")
    op.execute("UPDATE generations SET provider = 'ollama' WHERE model_name = 'gemma3:4b' AND provider IS NULL")
    op.execute("UPDATE generations SET provider = 'openai' WHERE model_name = 'gpt-4.1-mini' AND provider IS NULL")
    op.create_table(
        "generation_failures",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("draft_id", sa.Uuid(), sa.ForeignKey("drafts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_generation_failures_draft_id", "generation_failures", ["draft_id"])


def downgrade() -> None:
    op.drop_index("ix_generation_failures_draft_id", table_name="generation_failures")
    op.drop_table("generation_failures")
    op.drop_column("generations", "provider")
