from pydantic import BaseModel, Field


class AporteEiCreate(BaseModel):
    implementer_id: int = Field(gt=0)
    complementary_value: int = Field(gt=0, le=9007199254740991)


class AporteEiBase(AporteEiCreate):
    id: int
    name: str
    acronym: str
    identification_number: str | None = None
