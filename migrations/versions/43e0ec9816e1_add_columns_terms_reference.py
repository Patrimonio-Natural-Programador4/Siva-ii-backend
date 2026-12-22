"""add_columns_terms_reference

Revision ID: 43e0ec9816e1
Revises: b7d1ecece8c1
Create Date: 2026-12-03 11:30:28.764938

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '43e0ec9816e1'
down_revision: Union[str, Sequence[str], None] = 'b7d1ecece8c1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "terms_reference",
        sa.Column("approval_request_id", sa.BigInteger(), nullable=True),
    )
    op.add_column(
        "terms_reference",
        sa.Column("user_session_id", sa.BigInteger(), nullable=True),
    )
    op.add_column(
        "terms_reference",
        sa.Column("create_date", sa.TIMESTAMP(), nullable=True),
    )

    op.create_foreign_key(
        "fk_approval_request",
        "terms_reference",
        "approval_requests",
        ["approval_request_id"],
        ["approval_request_id"],
    )
    op.create_foreign_key(
        "fk_users",
        "terms_reference",
        "users",
        ["user_session_id"],
        ["id"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        "fk_users",
        "terms_reference",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_approval_request",
        "terms_reference",
        type_="foreignkey",
    )

    op.drop_column("terms_reference", "create_date")
    op.drop_column("terms_reference", "user_session_id")
    op.drop_column("terms_reference", "approval_request_id")
