from decimal import Decimal
from sqlalchemy import ForeignKeyConstraint, PrimaryKeyConstraint
from database.database import Base
from typing import Optional
from sqlalchemy import BigInteger, Integer, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import PrimaryKeyConstraint
from entity.Pidss import Pids
from entity.activities import Activities
from entity.agreements import Agreements
from entity.implementers import Implementers
# from entity.PreviousStudies import PreviousStudies

class AgreementImplementerExecution(Base):
    __tablename__ = 'agreement_implementer_execution'
    __table_args__ = (
        ForeignKeyConstraint(['id_activity'], ['activities.id'], name='agreement_implementer_execution_id_activity_fkey'),
        ForeignKeyConstraint(['id_agreetment'], ['agreements.id'], name='agreement_implementer_execution_id_agreetment_fkey'),
        ForeignKeyConstraint(['id_implementer'], ['implementers.id'], name='agreement_implementer_execution_id_implementer_fkey'),
        ForeignKeyConstraint(['id_pid'], ['pids.id'], name='agreement_implementer_execution_id_pid_fkey'),
        ForeignKeyConstraint(['id_previous_studies'], ['previous_studies.id'], name='agreement_implementer_execution_id_previous_studies_fkey'),
        ForeignKeyConstraint(['id_agreement_implementer'], ['agreement_implementer.id'], ondelete='CASCADE', name='fk_execution_aporte_fpn'),
        UniqueConstraint('id_agreement_implementer', 'id_implementer', name='uq_execution_aporte_entidad'),
        PrimaryKeyConstraint('id_execution', name='agreement_implementer_execution_pkey')
    )

    id_execution: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_agreetment: Mapped[Optional[int]] = mapped_column(Integer)
    id_implementer: Mapped[Optional[int]] = mapped_column(Integer)
    id_pid: Mapped[Optional[int]] = mapped_column(Integer)
    id_previous_studies: Mapped[Optional[int]] = mapped_column(Integer)
    id_activity: Mapped[Optional[int]] = mapped_column(Integer)
    id_agreement_implementer: Mapped[Optional[int]] = mapped_column(BigInteger)
    value: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 0))

    activities: Mapped[Optional['Activities']] = relationship('Activities')
    # agreements: Mapped[Optional['Agreements']] = relationship('Agreements', back_populates='agreement_implementer_execution')
    implementers: Mapped[Optional['Implementers']] = relationship('Implementers')
    pids: Mapped[Optional['Pids']] = relationship('Pids')
    # previous_studies: Mapped[Optional['PreviousStudies']] = relationship('PreviousStudies', back_populates='agreement_implementer_execution')