import decimal
from typing import Optional
from database.database import Base

from sqlalchemy import (
    BigInteger,
    ForeignKeyConstraint,
    Numeric,
    PrimaryKeyConstraint,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship


class PadModificationMovements(Base):
    __tablename__ = "pad_modification_movements"
    __table_args__ = (
        ForeignKeyConstraint(
            ["pad_approval_id"],
            ["pad_approval.id"],
            name="fk_pad_modification_movements_pad_approval",
        ),
        ForeignKeyConstraint(
            ["origin_line"],
            ["acquisitions.id"],
            name="fk_pad_modification_movements_origin_line",
        ),
        ForeignKeyConstraint(
            ["destination_line"],
            ["acquisitions.id"],
            name="fk_pad_modification_movements_destination_line",
        ),
        ForeignKeyConstraint(
            ["destination_mod_line_id"],
            ["pad_modification_lines.id"],
            name="fk_pad_modification_movements_mod_line",
        ),
        ForeignKeyConstraint(
            ["movement_pad_id"],
            ["movements_pads.id"],
            name="fk_pad_modification_movements_movements_pads",
        ),
        PrimaryKeyConstraint("id", name="pad_modification_movements_pkey"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    pad_approval_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    origin_line: Mapped[int] = mapped_column(
        BigInteger, nullable=False
    )  # línea que entrega
    destination_line: Mapped[Optional[int]] = mapped_column(
        BigInteger
    )  # línea existente que recibe
    destination_mod_line_id: Mapped[Optional[int]] = mapped_column(
        BigInteger
    )  # línea NUEVA que recibe
    quantity_to_assign: Mapped[decimal.Decimal] = mapped_column(
        Numeric(20, 2), nullable=False
    )
    movement_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="TRASLADO"
    )
    observation: Mapped[Optional[str]] = mapped_column(Text)
    movement_pad_id: Mapped[Optional[int]] = mapped_column(
        BigInteger
    )  # se llena al aprobar

    # RELACIONES
    approval: Mapped["PadApproval"] = relationship(
        "PadApproval", back_populates="movements"
    )
