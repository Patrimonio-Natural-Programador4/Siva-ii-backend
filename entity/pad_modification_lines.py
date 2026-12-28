import datetime
from typing import Optional
from sqlalchemy.orm import declarative_base
from database.database import Base 
import uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import JSON, BigInteger, Boolean, CheckConstraint, Text, ForeignKeyConstraint, ForeignKey,Index, Integer, PrimaryKeyConstraint, String, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import CITEXT, TIMESTAMP



class PadModificationLines(Base):
    __tablename__ = "pad_modification_lines"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pad_modification_lines_pkey"),
        
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    pad_approval_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    operation: Mapped[str] = mapped_column(String(10), nullable=False)
    temp_key: Mapped[Optional[str]] = mapped_column(String(100))
    acquisition_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    data_before: Mapped[Optional[str]] = mapped_column(JSONB(none_as_null=True))
    data_after: Mapped[Optional[str]] = mapped_column(JSONB(none_as_null=True), nullable=False)
    observation: Mapped[Optional[str]] = mapped_column(Text)
   
    
    class Config:
        from_attributes = True

 # RELACIONES

    #acquisitions_pad: Mapped[list["Acquisitions"]] = relationship("Acquisitions", back_populates="pad")
