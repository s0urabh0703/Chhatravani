from alembic import op
import sqlalchemy as sa
revision='9b8e42d3fa03'
down_revision='8a7d31c2e902'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('owner_audit',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('actor_id',sa.Integer(),sa.ForeignKey('users.id'),nullable=False),sa.Column('action',sa.String(50),nullable=False),sa.Column('target_id',sa.Integer(),nullable=False),sa.Column('before_data',sa.Text(),nullable=False),sa.Column('after_data',sa.Text(),nullable=False),sa.Column('reason',sa.String(500),nullable=False),sa.Column('created_at',sa.DateTime(),nullable=False))

def downgrade():
    raise RuntimeError('Audit history must not be destroyed by downgrade.')
