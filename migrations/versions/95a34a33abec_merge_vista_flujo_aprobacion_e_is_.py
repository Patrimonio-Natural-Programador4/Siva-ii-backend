"""merge vista flujo aprobacion e is_deleted documents_types_agreements

Revision ID: 95a34a33abec
Revises: 3bef9f3f82e7, f2abf15dcc1d
Create Date: 2026-12-01 18:03:37.662612

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '95a34a33abec'
down_revision: Union[str, Sequence[str], None] = ('3bef9f3f82e7', 'f2abf15dcc1d')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
