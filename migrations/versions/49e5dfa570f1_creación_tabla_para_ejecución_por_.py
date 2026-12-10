"""Creación tabla para ejecución por entidades

Revision ID: 49e5dfa570f1
Revises: d5c542a30504
Create Date: 2026-12-09 10:26:22.823917

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '49e5dfa570f1'
down_revision: Union[str, Sequence[str], None] = 'd5c542a30504'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE public.agreement_implementer_execution
(
    id_execution serial NOT NULL,
    id_agreetment integer,
    id_implementer integer,
    id_pid integer,
    id_previous_studies integer,
    id_activity integer,
    value numeric(18, 0),
    PRIMARY KEY (id_execution)
);


ALTER TABLE IF EXISTS public.agreement_implementer_execution
    ADD FOREIGN KEY (id_agreetment)
    REFERENCES public.agreements (id) MATCH SIMPLE
    ON UPDATE NO ACTION
    ON DELETE NO ACTION
    NOT VALID;

ALTER TABLE IF EXISTS public.agreement_implementer_execution
    ADD FOREIGN KEY (id_implementer)
    REFERENCES public.implementers (id) MATCH SIMPLE
    ON UPDATE NO ACTION
    ON DELETE NO ACTION
    NOT VALID;

ALTER TABLE IF EXISTS public.agreement_implementer_execution
    ADD FOREIGN KEY (id_pid)
    REFERENCES public.pids (id) MATCH SIMPLE
    ON UPDATE NO ACTION
    ON DELETE NO ACTION
    NOT VALID;

ALTER TABLE IF EXISTS public.agreement_implementer_execution
    ADD FOREIGN KEY (id_activity)
    REFERENCES public.activities (id) MATCH SIMPLE
    ON UPDATE NO ACTION
    ON DELETE NO ACTION
    NOT VALID;

ALTER TABLE IF EXISTS public.agreement_implementer_execution
    ADD FOREIGN KEY (id_previous_studies)
    REFERENCES public.previous_studies (id) MATCH SIMPLE
    ON UPDATE NO ACTION
    ON DELETE NO ACTION
    NOT VALID;

    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE IF EXISTS public.agreement_implementer_execution
            DROP CONSTRAINT IF EXISTS agreement_implementer_execution_id_previous_studies_fkey;

        ALTER TABLE IF EXISTS public.agreement_implementer_execution
            DROP CONSTRAINT IF EXISTS agreement_implementer_execution_id_activity_fkey;

        ALTER TABLE IF EXISTS public.agreement_implementer_execution
            DROP CONSTRAINT IF EXISTS agreement_implementer_execution_id_pid_fkey;

        ALTER TABLE IF EXISTS public.agreement_implementer_execution
            DROP CONSTRAINT IF EXISTS agreement_implementer_execution_id_implementer_fkey;

        ALTER TABLE IF EXISTS public.agreement_implementer_execution
            DROP CONSTRAINT IF EXISTS agreement_implementer_execution_id_agreetment_fkey;

        DROP TABLE IF EXISTS public.agreement_implementer_execution;
    """)

