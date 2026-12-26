"""Owner web session and TOTP replay protection."""
from alembic import op
import sqlalchemy as sa
revision = '8a7d31c2e902'
down_revision = '71c9a2e4b601'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('admin_session',sa.Column('owner_id',sa.Integer(),sa.ForeignKey('users.id'),primary_key=True),sa.Column('last_step',sa.BigInteger(),nullable=False),sa.Column('last_seen',sa.BigInteger(),nullable=False),sa.Column('expires_at',sa.BigInteger(),nullable=False),sa.Column('token_hash',sa.String(64),nullable=False),sa.Column('secret_hash',sa.String(64),nullable=False))

def downgrade():
    op.drop_table('admin_session')
