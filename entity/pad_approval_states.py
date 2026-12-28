import datetime
from typing import Optional
from sqlalchemy.orm import declarative_base
from database.database import Base 
from sqlalchemy import JSON, BigInteger, Boolean, CheckConstraint, Text, ForeignKeyConstraint, Index, Integer, PrimaryKeyConstraint, String, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import CITEXT, TIMESTAMP

class PadApprovalStates(Base):
    __tablename__ = 'pad_approval_states'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='pad_approval_states_pkey'),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    state: Mapped[Optional[str]] = mapped_column(Text)
  
    
    
