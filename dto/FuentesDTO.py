from pydantic import BaseModel, Field


class AporteFpnCreate(BaseModel):
    adquisition_id: int = Field(gt=0)
    pid_id: int = Field(gt=0)
    activity_id: int = Field(gt=0)
    complementary_value: int = Field(gt=0, le=9223372036854775807)


class AporteFpnBase(AporteFpnCreate):
    id: int
    pid_name: str | None = None
    pillar_name: str | None = None
    activity_code: str | None = None
    activity_description: str | None = None
    detail: str | None = None
