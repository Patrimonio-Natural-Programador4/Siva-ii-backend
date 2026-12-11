"""create_occupations_and_update_map_columns_tdr

Revision ID: 1d33a92e95ca
Revises: 43e0ec9816e1
Create Date: 2026-12-09 11:05:04.218870

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1d33a92e95ca'
down_revision: Union[str, Sequence[str], None] = '43e0ec9816e1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "occupations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("occupation_name", sa.Text(), nullable=False),
    )

    op.execute("""
        UPDATE map_columns_terms_reference
        SET
            table_name_relation = 'occupations',
            column_name_relation_id = 'id',
            column_name_description = 'occupation_name'
        WHERE column_name = 'position'
           OR table_name_relation IN ('position', 'occupations');
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("""
        UPDATE map_columns_terms_reference
        SET
            table_name_relation = 'persons',
            column_name_relation_id = 'id',
            column_name_description = 'position'
        WHERE table_name_relation = 'occupations';
    """)

    op.drop_table("occupations")
