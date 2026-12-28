from typing import Optional
from pydantic import BaseModel

class PadApprovalStatesBase(BaseModel):
    id: Optional[int] = None
    state: Optional[str] = None

    class Config:
        from_attributes = True
