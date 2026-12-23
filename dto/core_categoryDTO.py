from pydantic import BaseModel, ConfigDict


class CoreCategoryDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    core_name: str | None = None
