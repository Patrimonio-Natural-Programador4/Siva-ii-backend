"""merge migration heads

Revision ID: 394c7dcb8fc8
Revises: 32a725b9fa27, 9fcd4765f341
Create Date: 2026-12-15 12:20:36.326498

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '394c7dcb8fc8'
down_revision: Union[str, Sequence[str], None] = ('32a725b9fa27', '9fcd4765f341')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
