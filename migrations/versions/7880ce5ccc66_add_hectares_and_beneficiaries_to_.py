"""add hectares and beneficiaries to previous_studies

Revision ID: 7880ce5ccc66
Revises: 7fadca0a88e2
Create Date: 2026-12-22 19:45:59.482440

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "7880ce5ccc66"
down_revision: Union[str, Sequence[str], None] = "7fadca0a88e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "previous_studies",
        sa.Column("hectares", sa.Numeric(12, 2), nullable=True),
    )
    op.add_column(
        "previous_studies",
        sa.Column("beneficiaries", sa.Integer(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("previous_studies", "beneficiaries")
    op.drop_column("previous_studies", "hectares")
