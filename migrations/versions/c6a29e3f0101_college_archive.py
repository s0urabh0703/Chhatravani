"""Reversible institution archive flag."""
from alembic import op
import sqlalchemy as sa
revision = "c6a29e3f0101"
down_revision = "a19c53e4ab04"
branch_labels = None
depends_on = None
def upgrade():
    op.add_column("colleges", sa.Column("is_archived", sa.Boolean(), nullable=False, server_default="0"))
def downgrade():
    raise RuntimeError("Archive state must be preserved; use a reviewed recovery migration.")
