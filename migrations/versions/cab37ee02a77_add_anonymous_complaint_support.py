
"""add anonymous complaint support

Revision ID: cab37ee02a77
Revises: e924d3d389da
"""

from alembic import op
import sqlalchemy as sa

# Revision identifiers
revision = 'cab37ee02a77'
down_revision = 'e924d3d389da'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'complaints',
        sa.Column(
            'is_anonymous',
            sa.Boolean(),
            nullable=False,
            server_default=sa.text('0')
        )
    )


def downgrade():
    op.drop_column('complaints', 'is_anonymous')
