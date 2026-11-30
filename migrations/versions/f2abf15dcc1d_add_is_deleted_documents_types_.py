"""add is_deleted documents_types_agreements 25112026

Revision ID: f2abf15dcc1d
Revises: d35f13a251e5
Create Date: 2026-11-25 14:11:45.847710

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "f2abf15dcc1d"
down_revision: Union[str, Sequence[str], None] = "d35f13a251e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "documents_types_agreements",
        sa.Column("is_deleted", sa.Boolean(), nullable=True),
    )


def downgrade() -> None:

    op.drop_column("documents_types_agreements", "is_deleted")
