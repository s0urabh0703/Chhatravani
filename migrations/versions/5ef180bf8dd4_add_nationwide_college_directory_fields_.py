
"""Add nationwide college directory fields and optional designation

Revision ID: 5ef180bf8dd4
Revises: becac4d4c262
Create Date: 2026-12-20 23:07:14.633307

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = '5ef180bf8dd4'
down_revision = 'becac4d4c262'
branch_labels = None
depends_on = None


def upgrade():

    # Nationwide college directory fields
    with op.batch_alter_table(
        'colleges', schema=None
    ) as batch_op:

        batch_op.add_column(
            sa.Column('aishe_code', sa.String(50), nullable=True)
        )

        batch_op.add_column(
            sa.Column('state', sa.String(100), nullable=True)
        )

        batch_op.add_column(
            sa.Column('district', sa.String(100), nullable=True)
        )

        batch_op.add_column(
            sa.Column('pin_code', sa.String(6), nullable=True)
        )

        batch_op.add_column(
            sa.Column('institution_type', sa.String(100), nullable=True)
        )

        batch_op.add_column(
            sa.Column('ownership_type', sa.String(100), nullable=True)
        )

        batch_op.add_column(
            sa.Column('affiliated_university', sa.String(250), nullable=True)
        )

        batch_op.add_column(
            sa.Column('website', sa.String(255), nullable=True)
        )

        batch_op.add_column(
            sa.Column('data_source', sa.String(100), nullable=True)
        )

        batch_op.create_unique_constraint(
            'uq_colleges_aishe_code',
            ['aishe_code']
        )

    # Designation is no longer mandatory
    with op.batch_alter_table(
        'management_profiles', schema=None
    ) as batch_op:

        batch_op.alter_column(
            'designation',
            existing_type=mysql.VARCHAR(length=150),
            nullable=True
        )


def downgrade():

    # Restore required designation if rolling back.
    # Fill missing values before restoring NOT NULL.
    op.execute(
        sa.text(
            "UPDATE management_profiles "
            "SET designation = 'College Administration' "
            "WHERE designation IS NULL"
        )
    )

    with op.batch_alter_table(
        'management_profiles', schema=None
    ) as batch_op:

        batch_op.alter_column(
            'designation',
            existing_type=mysql.VARCHAR(length=150),
            nullable=False
        )

    with op.batch_alter_table(
        'colleges', schema=None
    ) as batch_op:

        batch_op.drop_constraint(
            'uq_colleges_aishe_code',
            type_='unique'
        )

        batch_op.drop_column('data_source')
        batch_op.drop_column('website')
        batch_op.drop_column('affiliated_university')
        batch_op.drop_column('ownership_type')
        batch_op.drop_column('institution_type')
        batch_op.drop_column('pin_code')
        batch_op.drop_column('district')
        batch_op.drop_column('state')
        batch_op.drop_column('aishe_code')