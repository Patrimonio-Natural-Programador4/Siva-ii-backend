import datetime

from pydantic import BaseModel, Field


class AgreementCoreDTO(BaseModel):
    agreement_id: int | None = None
    core_category_id: int  # core_id
    previous_studies_id: int | None = None
    porcentages_core: float = Field(ge=0, le=100)
    created_at: datetime.datetime | None = None
    updated_at: datetime.datetime | None = None
