"""Referencia de la ejecucion al aporte FPN de origen.

Revision ID: a92c7e4b601d
Revises: 49e5dfa570f1
"""
from alembic import op
import sqlalchemy as sa

revision = 'a92c7e4b601d'
down_revision = '49e5dfa570f1'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('agreement_implementer_execution', sa.Column('id_agreement_implementer', sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        'fk_execution_aporte_fpn', 'agreement_implementer_execution', 'agreement_implementer',
        ['id_agreement_implementer'], ['id'], ondelete='CASCADE',
    )
    op.create_unique_constraint(
        'uq_execution_aporte_entidad', 'agreement_implementer_execution',
        ['id_agreement_implementer', 'id_implementer'],
    )


def downgrade() -> None:
    op.drop_constraint('uq_execution_aporte_entidad', 'agreement_implementer_execution', type_='unique')
    op.drop_constraint('fk_execution_aporte_fpn', 'agreement_implementer_execution', type_='foreignkey')
    op.drop_column('agreement_implementer_execution', 'id_agreement_implementer')
