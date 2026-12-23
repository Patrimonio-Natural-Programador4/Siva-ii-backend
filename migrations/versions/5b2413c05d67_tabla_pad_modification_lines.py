"""tabla pad_modification_lines

Revision ID: 5b2413c05d67
Revises: 2524f2c7257c
Create Date: 2026-12-10 21:54:19.200268

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "5b2413c05d67"
down_revision: Union[str, Sequence[str], None] = "2524f2c7257c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "pad_modification_lines",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("pad_approval_id", sa.BigInteger(), nullable=False),
        sa.Column("operation", sa.String(10), nullable=False),
        sa.Column("temp_key", sa.String(100), nullable=True),
        sa.Column("acquisition_id", sa.BigInteger(), nullable=True),
        sa.Column("data_before", postgresql.JSONB(), nullable=True),
        sa.Column(
            "data_after",
            postgresql.JSONB(),
            nullable=False,
        ),
        sa.Column("observation", sa.Text(), nullable=True),
        sa.Column("created_acquisition_id", sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(
            ["pad_approval_id"],
            ["pad_approval.id"],
            name="fk_pad_mod_lines_pad_approval",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["acquisition_id"], ["acquisitions.id"], name="fk_pad_mod_lines_acquisition"
        ),
        sa.ForeignKeyConstraint(
            ["created_acquisition_id"],
            ["acquisitions.id"],
            name="fk_pad_mod_lines_created_acquisition",
        ),
    )
    op.create_index(
        "ix_pad_mod_lines_pad_approval", "pad_modification_lines", ["pad_approval_id"]
    )
    op.create_index(
        "ix_pad_mod_lines_acquisition", "pad_modification_lines", ["acquisition_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_pad_mod_lines_acquisition", table_name="pad_modification_lines")
    op.drop_index("ix_pad_mod_lines_pad_approval", table_name="pad_modification_lines")
    op.drop_table("pad_modification_lines")
