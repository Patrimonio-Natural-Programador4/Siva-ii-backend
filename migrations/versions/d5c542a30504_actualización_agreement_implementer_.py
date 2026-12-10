"""Actualización agreement_implementer para agregar los valores por pid

Revision ID: d5c542a30504
Revises: f2485bbf4c79
Create Date: 2026-12-07 05:01:38.275558

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd5c542a30504'
down_revision: Union[str, Sequence[str], None] = 'f2485bbf4c79'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade():
    op.execute("""
        
ALTER TABLE IF EXISTS public.agreement_implementer
    ALTER COLUMN agreement_id DROP NOT NULL;

ALTER TABLE IF EXISTS public.agreement_implementer
    ADD COLUMN pid_id integer;

ALTER TABLE IF EXISTS public.agreement_implementer
    ADD COLUMN activity_id integer;

ALTER TABLE IF EXISTS public.agreement_implementer
    ADD COLUMN adquisition_id integer;

ALTER TABLE IF EXISTS public.agreement_implementer
    ADD COLUMN is_temporary boolean;
ALTER TABLE IF EXISTS public.agreement_implementer
    ADD FOREIGN KEY (pid_id)
    REFERENCES public.pids (id) MATCH SIMPLE
    ON UPDATE NO ACTION
    ON DELETE NO ACTION
    NOT VALID;

ALTER TABLE IF EXISTS public.agreement_implementer
    ADD FOREIGN KEY (adquisition_id)
    REFERENCES public.acquisitions (id) MATCH SIMPLE
    ON UPDATE NO ACTION
    ON DELETE NO ACTION
    NOT VALID;

ALTER TABLE IF EXISTS public.agreement_implementer
    ADD FOREIGN KEY (activity_id)
    REFERENCES public.activities (id) MATCH SIMPLE
    ON UPDATE NO ACTION
    ON DELETE NO ACTION
    NOT VALID;


    """)
    # ### end Alembic commands ###
def downgrade():
    op.execute("""
        ALTER TABLE IF EXISTS public.agreement_implementer
            DROP COLUMN IF EXISTS pid_id;

        ALTER TABLE IF EXISTS public.agreement_implementer
            DROP COLUMN IF EXISTS activity_id;

        ALTER TABLE IF EXISTS public.agreement_implementer
            DROP COLUMN IF EXISTS adquisition_id;

        ALTER TABLE IF EXISTS public.agreement_implementer
            DROP COLUMN IF EXISTS is_temporary;

        ALTER TABLE IF EXISTS public.agreement_implementer
            DROP CONSTRAINT IF EXISTS agreement_implementer_pid_id_fkey;

        ALTER TABLE IF EXISTS public.agreement_implementer
            DROP CONSTRAINT IF EXISTS agreement_implementer_activity_id_fkey;

        ALTER TABLE IF EXISTS public.agreement_implementer
            DROP CONSTRAINT IF EXISTS agreement_implementer_adquisition_id_fkey;

    """)
