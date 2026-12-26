"""Add complaint community support table

Revision ID: 5241c98ea978
Revises: cab37ee02a77
Create Date: 2026-12-17 12:25:42.278174

"""

from alembic import op
import sqlalchemy as sa


# Revision identifiers, used by Alembic.
revision = '5241c98ea978'
down_revision = 'cab37ee02a77'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'complaint_supports',

        sa.Column(
            'id',
            sa.Integer(),
            nullable=False
        ),

        sa.Column(
            'complaint_id',
            sa.Integer(),
            nullable=False
        ),

        sa.Column(
            'user_id',
            sa.Integer(),
            nullable=False
        ),

        sa.Column(
            'created_at',
            sa.DateTime(),
            nullable=False
        ),

        sa.ForeignKeyConstraint(
            ['complaint_id'],
            ['complaints.id']
        ),

        sa.ForeignKeyConstraint(
            ['user_id'],
            ['users.id']
        ),

        sa.PrimaryKeyConstraint('id'),

        sa.UniqueConstraint(
            'complaint_id',
            'user_id',
            name='uq_complaint_user_support'
        )
    )


def downgrade():
    op.drop_table('complaint_supports')