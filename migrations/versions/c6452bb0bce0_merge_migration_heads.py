"""merge migration heads

Revision ID: c6452bb0bce0
Revises: 6b9d873ac79c, 7880ce5ccc66
Create Date: 2026-12-23 14:02:56.106073

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c6452bb0bce0'
down_revision: Union[str, Sequence[str], None] = ('6b9d873ac79c', '7880ce5ccc66')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
