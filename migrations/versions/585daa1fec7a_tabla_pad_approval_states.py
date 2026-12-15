"""tabla pad_approval_states

Revision ID: 585daa1fec7a
Revises: aed64df92305
Create Date: 2026-12-10 21:31:04.461908

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "585daa1fec7a"
down_revision: Union[str, Sequence[str], None] = "aed64df92305"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.create_table(
        "pad_approval_states",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("state", sa.String(50), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("pad_approval_states")
