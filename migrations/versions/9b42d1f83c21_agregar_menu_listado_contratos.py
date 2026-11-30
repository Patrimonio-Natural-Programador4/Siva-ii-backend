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
    INSERT INTO module_access (role_id, module_id, has_access)
    SELECT 1, 7, TRUE
    WHERE NOT EXISTS (
        SELECT 1 FROM module_access WHERE role_id = 1 AND module_id = 7
    );

    UPDATE menu
    SET url = 'contratos'
    WHERE menu_id = 11;

    INSERT INTO menu (menu_id, name, parent_menu_id, order_menu, module_id, icon, url)
    SELECT
        COALESCE((SELECT MAX(menu_id) FROM menu), 0) + 1,
        'Lista',
        11,
        1,
        7,
        'description',
        'listado'
    WHERE NOT EXISTS (
        SELECT 1 FROM menu WHERE parent_menu_id = 11 AND url = 'listado'
    );

    UPDATE menu
    SET name = 'Lista', order_menu = 1
    WHERE parent_menu_id = 11 AND url = 'listado';

    UPDATE menu
    SET name = 'TdR', order_menu = 2, url = 'tdr'
    WHERE parent_menu_id = 11 AND url IN ('listar', 'tdr');
    """)


def downgrade() -> None:
    """Revertir opción Contratos (listado) y restaurar rutas/labels de TDR."""
    op.execute("""
    DELETE FROM menu WHERE parent_menu_id = 11 AND url = 'listado';

    UPDATE menu
    SET name = 'TDR', order_menu = 1, url = 'listar'
    WHERE parent_menu_id = 11 AND url IN ('tdr', 'listar');

    UPDATE menu
    SET url = 'tdr'
    WHERE menu_id = 11;
    """)
