
"""Add management profiles responses and activity history

Revision ID: becac4d4c262
Revises: 5241c98ea978
Create Date: 2026-12-20 22:56:05.802813

"""

from alembic import op
import sqlalchemy as sa


# Revision identifiers, used by Alembic.
revision = 'becac4d4c262'
down_revision = '5241c98ea978'
branch_labels = None
depends_on = None


def upgrade():

    # Management profiles
    op.create_table(
        'management_profiles',

        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('designation', sa.String(length=150), nullable=False),
        sa.Column('verification_status', sa.String(length=30), nullable=False),
        sa.Column('approved_college_id', sa.Integer(), nullable=True),
        sa.Column('approved_by', sa.Integer(), nullable=True),
        sa.Column('approved_at', sa.DateTime(), nullable=True),
        sa.Column('rejection_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),

        sa.CheckConstraint(
            "(verification_status = 'Approved' "
            "AND approved_college_id IS NOT NULL) "
            "OR (verification_status IN "
            "('Pending', 'Rejected', 'Suspended') "
            "AND approved_college_id IS NULL)",
            name='ck_management_approval_slot'
        ),

        sa.ForeignKeyConstraint(['approved_by'], ['users.id']),
        sa.ForeignKeyConstraint(['approved_college_id'], ['colleges.id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),

        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('approved_college_id'),
        sa.UniqueConstraint('user_id')
    )

    # Complaint activity history
    op.create_table(
        'complaint_activity',

        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('complaint_id', sa.Integer(), nullable=False),
        sa.Column('performed_by', sa.Integer(), nullable=True),
        sa.Column('action_type', sa.String(length=50), nullable=False),
        sa.Column('old_status', sa.String(length=30), nullable=True),
        sa.Column('new_status', sa.String(length=30), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),

        sa.ForeignKeyConstraint(['complaint_id'], ['complaints.id']),
        sa.ForeignKeyConstraint(['performed_by'], ['users.id']),

        sa.PrimaryKeyConstraint('id')
    )

    with op.batch_alter_table(
        'complaint_activity', schema=None
    ) as batch_op:

        batch_op.create_index(
            batch_op.f('ix_complaint_activity_complaint_id'),
            ['complaint_id'],
            unique=False
        )

    # Official complaint responses
    op.create_table(
        'complaint_responses',

        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('complaint_id', sa.Integer(), nullable=False),
        sa.Column('responded_by', sa.Integer(), nullable=False),
        sa.Column('response_text', sa.Text(), nullable=False),
        sa.Column('response_type', sa.String(length=30), nullable=False),
        sa.Column('evidence_path', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),

        sa.ForeignKeyConstraint(['complaint_id'], ['complaints.id']),
        sa.ForeignKeyConstraint(['responded_by'], ['users.id']),

        sa.PrimaryKeyConstraint('id')
    )

    with op.batch_alter_table(
        'complaint_responses', schema=None
    ) as batch_op:

        batch_op.create_index(
            batch_op.f('ix_complaint_responses_complaint_id'),
            ['complaint_id'],
            unique=False
        )


def downgrade():

    op.drop_table('complaint_responses')
    op.drop_table('complaint_activity')
    op.drop_table('management_profiles')