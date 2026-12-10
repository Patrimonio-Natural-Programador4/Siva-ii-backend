from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_serializer


class ImplementerCreateBase(BaseModel):
    id:Optional[int] = None
    acronym:Optional[str] = None
    name:Optional[str] = None
    identification_type:Optional[int] = None
    type_id:Optional[int] = None
    created_at:Optional[datetime] = None
    updated_at:Optional[datetime] = None
    description: Optional[str] = None
    identification_number: Optional[int] = None
    identification_dv: Optional[int] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    web_page: Optional[str] = None
    manager: Optional[str] = None
    is_international: Optional[bool] = False
    sicof_name: Optional[str] = None


class ImplementerSearchResult(BaseModel):
    id: int
    name: str
    acronym: str
    identification_number: Optional[str] = None
   
    name: str = Field(min_length=1, max_length=100)
    acronym: str = Field(min_length=1, max_length=50)
    identification_type: int
    type_id: Optional[int] = None
    description: Optional[str] = None
    identification_number: Optional[int] = Field(default=None, ge=0, le=9223372036854775807)
    identification_dv: Optional[int] = Field(default=None, ge=0, le=9)
    address: Optional[str] = Field(default=None, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=100, pattern=r'^[0-9]*$')
    email: Optional[str] = Field(default=None, max_length=120)
    web_page: Optional[str] = Field(default=None, max_length=255)
    manager: Optional[str] = Field(default=None, max_length=255)
    is_international: Optional[bool] = False
    sicof_name: Optional[str] = Field(default=None, max_length=225)


class ImplementerBase(BaseModel):
    id: int
    name: str
    acronym: str
    identification_type: int
    type_id: Optional[int] = None
    description: Optional[str] = None
    identification_number: Optional[int] = None
    identification_dv: Optional[int] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    web_page: Optional[str] = None
    manager: Optional[str] = None
    is_international: Optional[bool] = None
    sicof_name: Optional[str] = None
    implementer_type_name: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @field_serializer('identification_number')
    def serialize_identification_number(self, value: Optional[int]) -> Optional[str]:
        return str(value) if value is not None else None
