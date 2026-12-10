from pydantic import BaseModel, Field


class ValorEjecucion(BaseModel):
    implementer_id: int = Field(gt=0)
    value: int = Field(ge=0, le=9007199254740991)


class EjecucionAporte(BaseModel):
    adquisition_id: int = Field(gt=0)
    valores: list[ValorEjecucion]
