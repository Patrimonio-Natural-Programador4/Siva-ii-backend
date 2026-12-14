"""tabla pad_approval

Revision ID: 2524f2c7257c
Revises: 585daa1fec7a
Create Date: 2026-12-10 21:35:26.864534

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "2524f2c7257c"
down_revision: Union[str, Sequence[str], None] = "585daa1fec7a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "pad_approval",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "guid",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("code", sa.String(50), nullable=True),
        sa.Column("has_create_line", sa.Boolean(), nullable=False),
        sa.Column("has_edit_line", sa.Boolean(), nullable=False),
        sa.Column("has_movements", sa.Boolean(), nullable=False),
        sa.Column("justification", sa.Text(), nullable=False),
        sa.Column("pad_approval_states_id", sa.BigInteger(), nullable=False),
        sa.Column("approval_request_id", sa.Integer(), nullable=True),
        sa.Column("applied_at", sa.TIMESTAMP(), nullable=True),
        sa.Column("user_session", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(), nullable=False),
        sa.Column("program_id", sa.BigInteger(), nullable=False),
        sa.Column("pad_status_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["pad_approval_states_id"],
            ["pad_approval_states.id"],
            name="fk_pad_approval_state",
        ),
        sa.ForeignKeyConstraint(
            ["approval_request_id"],
            ["approval_requests.approval_request_id"],
            name="fk_pad_approval_approval_request",
        ),
        sa.ForeignKeyConstraint(
            ["program_id"], ["programs.id"], name="fk_pad_approval_program"
        ),
        sa.ForeignKeyConstraint(
            ["pad_status_id"], ["padstatus.id"], name="fk_pad_approval_pad_status"
        ),
    )

    op.create_index(
        "ix_pad_approval_states_id", "pad_approval", ["pad_approval_states_id"]
    )
    op.create_index(
        "ix_pad_approval_approval_request", "pad_approval", ["approval_request_id"]
    )
    op.create_index("ix_pad_approval_program", "pad_approval", ["program_id"])


def downgrade() -> None:

    op.drop_index("ix_pad_approval_program", table_name="pad_approval")
    op.drop_index("ix_pad_approval_approval_request", table_name="pad_approval")
    op.drop_index("ix_pad_approval_states_id", table_name="pad_approval")
    op.drop_table("pad_approval")
