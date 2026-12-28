from typing import Optional
from pydantic import BaseModel
from typing import Any, Optional

class PadApprovalStatesBase(BaseModel):
    id: Optional[int] = None
    pad_approval_id: Optional[int] = None
    operation: Optional[str] = None
    temp_key: Optional[str] = None
    acquisition_id: Optional[int] = None
    data_before: Optional[dict[str, Any]] = None
    data_after: Optional[dict[str, Any]] = None
    observation: Optional[str] = None
    
    class Config:
        from_attributes = True
