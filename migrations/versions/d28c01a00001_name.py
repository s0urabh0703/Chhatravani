from alembic import op
import sqlalchemy as sa
revision = "d28c01a00001"
down_revision = "d27c01a00001"
branch_labels = None
depends_on = None

def upgrade():
    op.alter_column("colleges", "name", existing_type=sa.String(200), type_=sa.String(300), existing_nullable=False)

def downgrade():
    raise RuntimeError("Use reviewed backup recovery; names may exceed 200 characters.")
