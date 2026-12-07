import datetime
from typing import Optional
from sqlalchemy.orm import declarative_base
from database.database import Base 
import uuid

from sqlalchemy import JSON, BigInteger, Boolean, CheckConstraint, Text, ForeignKeyConstraint, Index, Integer, PrimaryKeyConstraint, String, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import CITEXT, TIMESTAMP
from entity.implementers import Implementers

class AgreementImplementer(Base):
    __tablename__ = 'agreement_implementer'
    __table_args__ = (
        ForeignKeyConstraint(['activity_id'], ['activities.id'], name='agreement_implementer_activity_id_fkey'),
        ForeignKeyConstraint(['adquisition_id'], ['acquisitions.id'], name='agreement_implementer_adquisition_id_fkey'),
        # ForeignKeyConstraint(['agreement_id'], ['agreements.id'], name='agreement_implementer_agreement_id_foreign'),
        ForeignKeyConstraint(['id_previous_studies'], ['previous_studies.id'], name='agreement_implementer_id_previous_studies_fkey'),
        ForeignKeyConstraint(['implementer_id'], ['implementers.id'], name='agreement_implementer_implementer_id_foreign'),
        ForeignKeyConstraint(['pid_id'], ['pids.id'], name='agreement_implementer_pid_id_fkey'),
        PrimaryKeyConstraint('id', name='agreement_implementer_pkey')
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    agreement_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    id_previous_studies: Mapped[Optional[int]] = mapped_column(Integer)
    implementer_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    complementary_value: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default=text("'0'::bigint"))
    is_leading: Mapped[Optional[bool]] = mapped_column(Boolean().evaluates_none(), server_default=text('false'))
    label: Mapped[Optional[str]] = mapped_column(String(15))
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(TIMESTAMP(precision=6))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(TIMESTAMP(precision=6))
    pid_id: Mapped[Optional[int]] = mapped_column(Integer)
    activity_id: Mapped[Optional[int]] = mapped_column(Integer)
    adquisition_id: Mapped[Optional[int]] = mapped_column(Integer)
    is_temporary: Mapped[Optional[bool]] = mapped_column(Boolean)

    # agreement: Mapped['Agreements'] = relationship('Agreements', back_populates='agreement_implementer')
    implementer: Mapped['Implementers'] = relationship('Implementers')
