"""merge migration heads

Revision ID: 6b9d873ac79c
Revises: 1d33a92e95ca, 7fadca0a88e2
Create Date: 2026-12-22 14:28:36.552667

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6b9d873ac79c'
down_revision: Union[str, Sequence[str], None] = ('1d33a92e95ca', '7fadca0a88e2')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
