"""Keep edited replies alongside their original generated text."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("generations", sa.Column("edited_subject", sa.String(255)))
    op.add_column("generations", sa.Column("edited_body", sa.Text()))


def downgrade() -> None:
    op.drop_column("generations", "edited_body")
    op.drop_column("generations", "edited_subject")
