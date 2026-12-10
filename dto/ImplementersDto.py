from typing import Optional
from pydantic import BaseModel
from datetime import datetime
from decimal import Decimal

class ImplementerBase(BaseModel):
     id:Optional[int] = None
     acronym:Optional[str] = None
     name:Optional[str] = None
     identification_type:Optional[int] = None
     type_id:Optional[int] = None
     implementer_type_name: Optional[str] = None 
     created_at:Optional[datetime] = None
     updated_at:Optional[datetime] = None
        
class Config:
        from_attributes = True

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
   
