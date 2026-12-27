"""add work order approval fields

Revision ID: 8f3c2a1b4d5e
Revises: 5a0d10e9a574
Create Date: 2026-12-27 21:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8f3c2a1b4d5e'
down_revision: Union[str, Sequence[str], None] = '5a0d10e9a574'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'work_orders',
        sa.Column('approval_note', sa.Text(), nullable=True),
    )
    op.add_column(
        'work_orders',
        sa.Column('agent_thread_id', sa.Text(), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('work_orders', 'agent_thread_id')
    op.drop_column('work_orders', 'approval_note')
