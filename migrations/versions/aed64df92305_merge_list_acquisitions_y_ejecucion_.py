"""merge list_acquisitions y ejecucion_aporte_fpn

Revision ID: aed64df92305
Revises: 9501ffd7a2cc, a92c7e4b601d
Create Date: 2026-12-10 12:16:04.108185

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'aed64df92305'
down_revision: Union[str, Sequence[str], None] = ('9501ffd7a2cc', 'a92c7e4b601d')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
