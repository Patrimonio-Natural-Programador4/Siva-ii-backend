"""add_columns_table_previous_studies_18122026

Revision ID: 612329ff6276
Revises: 394c7dcb8fc8
Create Date: 2026-12-18 15:24:44.462304

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "612329ff6276"
down_revision: Union[str, Sequence[str], None] = "394c7dcb8fc8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "previous_studies",
        sa.Column("region_id", sa.BigInteger, nullable=True),
    )

    op.create_foreign_key(
        "fk_previous_studies_region_id",
        "previous_studies",
        "regions",
        ["region_id"],
        ["id"],
    )

    op.create_index("ix_previous_studies_region_id", "previous_studies", ["region_id"])

    op.add_column("previous_studies", sa.Column("department", sa.Text, nullable=True))
    op.add_column("previous_studies", sa.Column("municipality", sa.Text, nullable=True))

    op.add_column("previous_studies", sa.Column("village", sa.Text, nullable=True))

    op.add_column(
        "previous_studies", sa.Column("have_aatis", sa.Boolean, nullable=True)
    )

    op.add_column("previous_studies", sa.Column("aatis", sa.Text, nullable=True))

    op.add_column("previous_studies", sa.Column("councils", sa.Text, nullable=True))

    op.add_column("previous_studies", sa.Column("resguardo", sa.Text, nullable=True))


def downgrade() -> None:

    op.drop_column("previous_studies", "department")
    op.drop_column("previous_studies", "municipality")
    op.drop_column("previous_studies", "village")
    op.drop_column("previous_studies", "have_aatis")
    op.drop_column("previous_studies", "aatis")
    op.drop_column("previous_studies", "councils")
    op.drop_column("previous_studies", "resguardo")
    op.drop_constraint(
        "fk_previous_studies_region_id", "previous_studies", type_="foreignkey"
    )
    op.drop_column("previous_studies", "region_id")
