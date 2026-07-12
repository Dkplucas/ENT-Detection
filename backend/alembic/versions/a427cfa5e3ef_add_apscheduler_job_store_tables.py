"""Add APScheduler job store tables

Revision ID: a427cfa5e3ef
Revises: c2202032ee36
Create Date: 2026-07-05 20:44:02.501200

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a427cfa5e3ef'
down_revision: Union[str, Sequence[str], None] = 'c2202032ee36'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'apscheduler_jobs',
        sa.Column('id', sa.String(191), nullable=False),
        sa.Column('next_run_time', sa.Float()),
        sa.Column('job_state', sa.LargeBinary(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('apscheduler_jobs')
