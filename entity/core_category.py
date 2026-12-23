from sqlalchemy import BigInteger, PrimaryKeyConstraint, Text
from sqlalchemy.orm import Mapped, mapped_column
from typing import Optional
from database.database import Base


class CoreCategory(Base):
    __tablename__ = "core_category"
    __table_args__ = (PrimaryKeyConstraint("id", name="core_category_pkey"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    core_name: Mapped[Optional[str]] = mapped_column(Text)
