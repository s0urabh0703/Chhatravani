from alembic import op
import sqlalchemy as sa
revision='a19c53e4ab04'
down_revision='9b8e42d3fa03'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('users',sa.Column('session_version',sa.String(64),nullable=False,server_default='0'))

def downgrade():
    raise RuntimeError('Session revocation state must not be removed.')
