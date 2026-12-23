from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel


class RegionsBase(BaseModel):

    id: Optional[int] = None
    code: Optional[str] = None
    region_id: Optional[int] = None
    name: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    lat: Optional[Decimal] = None
    long: Optional[Decimal] = None

    class Config:
        from_attributes = True


class RegionsCreateBase(BaseModel):

    code: Optional[str] = None
    region_id: Optional[int] = None
    name: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    lat: Optional[Decimal] = None
    long: Optional[Decimal] = None
