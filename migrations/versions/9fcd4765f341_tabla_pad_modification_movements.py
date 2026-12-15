"""tabla pad_modification_movements

Revision ID: 9fcd4765f341
Revises: 5b2413c05d67
Create Date: 2026-12-10 22:00:58.072592

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "9fcd4765f341"
down_revision: Union[str, Sequence[str], None] = "5b2413c05d67"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "pad_modification_movements",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("pad_approval_id", sa.BigInteger(), nullable=False),
        sa.Column("origin_line", sa.BigInteger(), nullable=False),
        sa.Column("destination_line", sa.BigInteger(), nullable=True),
        sa.Column("destination_mod_line_id", sa.BigInteger(), nullable=True),
        sa.Column("quantity_to_assign", sa.Numeric(20, 2), nullable=False),
        sa.Column("movement_type", sa.String(10), nullable=False),
        sa.Column("observation", sa.Text(), nullable=True),
        sa.Column("movement_pad_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["pad_approval_id"],
            ["pad_approval.id"],
            name="fk_pad_mod_mov_pad_approval",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["origin_line"], ["acquisitions.id"], name="fk_pad_mod_mov_origin_line"
        ),
        sa.ForeignKeyConstraint(
            ["destination_line"],
            ["acquisitions.id"],
            name="fk_pad_mod_mov_destination_line",
        ),
        sa.ForeignKeyConstraint(
            ["destination_mod_line_id"],
            ["pad_modification_lines.id"],
            name="fk_pad_mod_mov_destination_mod_line",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["movement_pad_id"],
            ["movements_pads.id"],
            name="fk_pad_mod_mov_movement_pad",
        ),
    )
    op.create_index(
        "ix_pad_mod_mov_pad_approval", "pad_modification_movements", ["pad_approval_id"]
    )
    op.create_index(
        "ix_pad_mod_mov_origin_line", "pad_modification_movements", ["origin_line"]
    )


def downgrade() -> None:
    op.drop_index("ix_pad_mod_mov_origin_line", table_name="pad_modification_movements")
    op.drop_index(
        "ix_pad_mod_mov_pad_approval", table_name="pad_modification_movements"
    )
    op.drop_table("pad_modification_movements")
