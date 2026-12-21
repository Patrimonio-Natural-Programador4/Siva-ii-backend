"""add_column_previous_studies_id_to_table_agreements_core_18122026

Revision ID: 7fadca0a88e2
Revises: 612329ff6276
Create Date: 2026-12-18 15:54:41.317137

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "7fadca0a88e2"
down_revision: Union[str, Sequence[str], None] = "612329ff6276"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "agreements_core",
        sa.Column(
            "previous_studies_id",
            sa.BigInteger,
            nullable=True,
        ),
    )

    op.create_foreign_key(
        "fk_agreements_core_previous_studies_id",
        "agreements_core",
        "previous_studies",
        ["previous_studies_id"],
        ["id"],
    )

    op.create_index(
        "ix_agreements_core_previous_studies_id",
        "agreements_core",
        ["previous_studies_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_agreements_core_previous_studies_id", table_name="agreements_core"
    )
    op.drop_constraint(
        "fk_agreements_core_previous_studies_id", "agreements_core", type_="foreignkey"
    )
    op.drop_column("agreements_core", "previous_studies_id")
