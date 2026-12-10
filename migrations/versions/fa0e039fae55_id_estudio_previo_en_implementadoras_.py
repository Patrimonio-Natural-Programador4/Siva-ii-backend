"""id estudio previo en implementadoras por acuerdo

Revision ID: fa0e039fae55
Revises: b7d1ecece8c1
Create Date: 2026-12-04 09:52:01.532356

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fa0e039fae55'
down_revision: Union[str, Sequence[str], None] = 'b7d1ecece8c1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.execute("""
        ALTER TABLE IF EXISTS public.agreement_implementer
    ADD COLUMN id_previous_studies integer;
ALTER TABLE IF EXISTS public.agreement_implementer
    ADD FOREIGN KEY (id_previous_studies)
    REFERENCES public.previous_studies (id) MATCH SIMPLE
    ON UPDATE NO ACTION
    ON DELETE NO ACTION
    NOT VALID;

    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE IF EXISTS public.agreement_implementer
            DROP CONSTRAINT IF EXISTS agreement_implementer_id_previous_studies_fkey;

        ALTER TABLE IF EXISTS public.agreement_implementer
            DROP COLUMN IF EXISTS id_previous_studies;
    """)

