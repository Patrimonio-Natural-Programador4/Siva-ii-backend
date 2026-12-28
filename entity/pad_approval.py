import datetime
from typing import Optional
from database.database import Base
import uuid

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKeyConstraint,
    PrimaryKeyConstraint,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from entity.programs import Programs
from entity.pad_approval_states import PadApprovalStates
from entity.pad_modification_lines import PadModificationLines

from entity.pad_modifications_movements import PadModificationMovements


class PadApproval(Base):
    __tablename__ = "pad_approval"
    __table_args__ = (
        ForeignKeyConstraint(
            ["approval_request_id"],
            ["approval_requests.approval_request_id"],
            name="fk_pad_approval_approval_request",
        ),
        ForeignKeyConstraint(
            ["pad_approval_states_id"],
            ["pad_approval_states.id"],
            name="fk_pad_approval_pad_approval_states",
        ),
        ForeignKeyConstraint(
            ["program_id"], ["programs.id"], name="fk_pad_approval_programs"
        ),
        ForeignKeyConstraint(
            ["pad_status_id"], ["padstatus.id"], name="fk_pad_approval_padstatus"
        ),
        PrimaryKeyConstraint("id", name="pad_approval_pkey"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    guid: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, server_default=text("gen_random_uuid()")
    )
    code: Mapped[Optional[str]] = mapped_column(Text)  # VA-II-MOD-059-2026
    has_create_line: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    has_edit_line: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_movements: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    justification: Mapped[str] = mapped_column(Text, nullable=False)
    pad_approval_states_id: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=1
    )
    approval_request_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    applied_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime)
    user_session: Mapped[Optional[int]] = mapped_column(BigInteger)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
    program_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    pad_status_id: Mapped[int] = mapped_column(BigInteger, nullable=False)

    # RELACIONES
    state: Mapped["PadApprovalStates"] = relationship(
        "PadApprovalStates", lazy="joined"
    )
    program: Mapped["Programs"] = relationship("Programs", lazy="joined")
    lines: Mapped[list["PadModificationLines"]] = relationship(
        "PadModificationLines",
        back_populates="approval",
        cascade="all, delete-orphan",
        order_by="PadModificationLines.id",
    )

    """ movements: Mapped[list["PadModificationMovements"]] = relationship(
        "PadModificationMovements",
        back_populates="approval",
        cascade="all, delete-orphan",
        order_by="PadModificationMovements.id",
    )"""
