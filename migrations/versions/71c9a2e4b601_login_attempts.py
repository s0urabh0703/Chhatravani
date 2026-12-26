"""Shared login throttling buckets."""
from alembic import op
import sqlalchemy as sa
revision = '71c9a2e4b601'
down_revision = '5ef180bf8dd4'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('login_attempts', sa.Column('bucket',sa.String(64),primary_key=True), sa.Column('window_id',sa.BigInteger(),primary_key=True), sa.Column('attempts',sa.Integer(),nullable=False))
    op.create_index('ix_login_attempts_window','login_attempts',['window_id'])

def downgrade():
    op.drop_table('login_attempts')
