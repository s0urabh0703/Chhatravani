"""Optional city, never inferred from district."""
from alembic import op
import sqlalchemy as sa
revision = "d27c01a00001"
down_revision = "c6a29e3f0101"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("colleges", sa.Column("city", sa.String(100), nullable=True))

def downgrade():
    raise RuntimeError("Preserve city data; use a reviewed recovery migration.")
