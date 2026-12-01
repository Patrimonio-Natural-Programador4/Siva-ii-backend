"""merge migration heads

Revision ID: b7d1ecece8c1
Revises: 7adcd2449043, a3d8b5e17c62
Create Date: 2026-12-01 08:22:54.318038

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7d1ecece8c1'
down_revision: Union[str, Sequence[str], None] = ('7adcd2449043', 'a3d8b5e17c62')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
