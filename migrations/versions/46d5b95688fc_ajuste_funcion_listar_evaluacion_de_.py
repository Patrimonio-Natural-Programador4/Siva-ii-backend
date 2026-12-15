"""Ajuste funcion listar evaluacion de capacidades

Revision ID: 46d5b95688fc
Revises: 4b70a827caee
Create Date: 2026-09-21 15:08:35.764165

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '46d5b95688fc'
down_revision: Union[str, Sequence[str], None] = '4b70a827caee'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE public.agreement_implementer_execution
VALIDATE CONSTRAINT agreement_implementer_execution_id_agreetment_fkey;

ALTER TABLE public.agreement_implementer_execution
VALIDATE CONSTRAINT agreement_implementer_execution_id_implementer_fkey;

ALTER TABLE public.agreement_implementer_execution
VALIDATE CONSTRAINT agreement_implementer_execution_id_pid_fkey;

ALTER TABLE public.agreement_implementer_execution
VALIDATE CONSTRAINT agreement_implementer_execution_id_activity_fkey;

ALTER TABLE public.agreement_implementer_execution
VALIDATE CONSTRAINT agreement_implementer_execution_id_previous_studies_fkey;

    """)


def downgrade() -> None:
    op.execute("""

    """)

