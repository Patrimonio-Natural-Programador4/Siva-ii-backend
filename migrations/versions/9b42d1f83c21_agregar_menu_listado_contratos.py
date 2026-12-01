"""agregar_menu_listado_contratos

Revision ID: 9b42d1f83c21
Revises: d35f13a251e5
Create Date: 2026-11-25 12:08:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9b42d1f83c21'
down_revision: Union[str, Sequence[str], None] = 'd35f13a251e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
    
    """)


def downgrade() -> None:
    """Revertir opción Contratos (listado) y restaurar rutas/labels de TDR."""
    op.execute("""
    
    """)
