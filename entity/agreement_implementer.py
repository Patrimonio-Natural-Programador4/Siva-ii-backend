import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, ForeignKeyConstraint, Integer, String
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.database import Base
from entity.implementers import Implementers


class AgreementImplementer(Base):
    __tablename__ = "agreement_implementer"
    __table_args__ = (
        ForeignKeyConstraint(
            ["agreement_id"], ["agreements.id"],
            name="agreement_implementer_agreement_id_foreign",
        ),
        ForeignKeyConstraint(
            ["implementer_id"], ["implementers.id"],
            name="agreement_implementer_implementer_id_foreign",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    agreement_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    implementer_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    is_leading: Mapped[Optional[bool]] = mapped_column(Boolean)
    label: Mapped[Optional[str]] = mapped_column(String(15))
    complementary_value: Mapped[int] = mapped_column(BigInteger, nullable=False)
    id_previous_studies: Mapped[Optional[int]] = mapped_column(Integer)
    pid_id: Mapped[Optional[int]] = mapped_column(Integer)
    activity_id: Mapped[Optional[int]] = mapped_column(Integer)
    adquisition_id: Mapped[Optional[int]] = mapped_column(Integer)
    is_temporary: Mapped[Optional[bool]] = mapped_column(Boolean)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(TIMESTAMP(precision=6))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(TIMESTAMP(precision=6))

    implementer: Mapped["Implementers"] = relationship("Implementers")
