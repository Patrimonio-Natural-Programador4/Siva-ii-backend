import datetime
import decimal
from typing import Optional

from sqlalchemy import BigInteger, ForeignKeyConstraint, Numeric, PrimaryKeyConstraint
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.database import Base
from entity.core_category import CoreCategory


class AgreementCore(Base):
    __tablename__ = "agreements_core"
    __table_args__ = (
        ForeignKeyConstraint(
            ["agreement_id"],
            ["agreements.id"],
            name="agreements_core_agreement_id_foreign",
        ),
        ForeignKeyConstraint(
            ["core_id"], ["core_category.id"], name="agreements_core_core_id_foreign"
        ),
        ForeignKeyConstraint(
            ["previous_studies_id"],
            ["previous_studies.id"],
            name="fk_agreements_core_previous_studies",
        ),
        PrimaryKeyConstraint("agreement_id", "core_id", name="agreements_core_pkey"),
    )

    agreement_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    core_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    previous_studies_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    porcentages_core: Mapped[Optional[decimal.Decimal]] = mapped_column(Numeric(5, 2))
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(
        TIMESTAMP(precision=6), default=datetime.datetime.now
    )
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(
        TIMESTAMP(precision=6), default=datetime.datetime.now
    )

    core: Mapped["CoreCategory"] = relationship("CoreCategory")
