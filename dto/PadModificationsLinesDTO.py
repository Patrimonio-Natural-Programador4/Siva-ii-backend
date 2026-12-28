from decimal import Decimal
from typing import Any, Optional
from pydantic import BaseModel


class PadModificationsLinesBase(BaseModel):
    id: Optional[int] = None
    pad_approval_id: Optional[int] = None
    operation: Optional[str] = None  # 'CREATE' o 'EDIT'
    temp_key: Optional[str] = None  # 'NUEVA-1' (CREATE)
    acquisition_id: Optional[int] = None  # línea que se edita ( EDIT)
    data_before: Optional[dict[str, Any]] = None  # valores actuales (EDIT)
    data_after: Optional[dict[str, Any]] = None  # valores nuevos
    observation: Optional[str] = None
    created_acquisition_id: Optional[int] = None  # línea creada al aprobar (CREATE)

    class Config:
        from_attributes = True


class LineaEditableData(BaseModel):

    description: Optional[str] = None
    detail: Optional[str] = None
    observations: Optional[str] = None
    pid_id: Optional[int] = None
    activity_id: Optional[int] = None
    expense_category_id: Optional[int] = None
    purchase_type_id: Optional[int] = None
    general_cat_id: Optional[int] = None
    rubro_id: Optional[int] = None
    kfw_id: Optional[int] = None
    contracts_qty: Optional[int] = None
    person_id_implementer: Optional[int] = None
    person_id_executer: Optional[int] = None

    class Config:
        from_attributes = True


class LineaNuevaData(LineaEditableData):

    type: Optional[str] = "0"
    trm: Optional[Decimal] = None
    initial_budget_cop: Optional[Decimal] = Decimal(0)
    initial_budget_usd: Optional[Decimal] = Decimal(0)
    initial_budget_eur: Optional[Decimal] = Decimal(0)

    class Config:
        from_attributes = True


class LineaNuevaIn(BaseModel):
    temp_key: Optional[str] = None  # 'NUEVA-1'
    data: Optional[LineaNuevaData] = None
    observation: Optional[str] = None

    class Config:
        from_attributes = True


class LineaEditadaIn(BaseModel):
    acquisition_id: Optional[int] = None  # línea de acquisitions que se edita
    data: Optional[LineaEditableData] = None
    observation: Optional[str] = None

    class Config:
        from_attributes = True


class AsignarRubroItem(BaseModel):
    acquisition_id: Optional[int] = None
    rubro_id: Optional[int] = None

    class Config:
        from_attributes = True


class LineaOut(PadModificationsLinesBase):

    pass


class LineaPadOption(BaseModel):

    id: Optional[int] = None
    process_number: Optional[int] = None
    code: Optional[str] = None
    pad_name: Optional[str] = None
    activity_code: Optional[str] = None
    rubro_largo: Optional[str] = None
    rubro_corto: Optional[str] = None
    detail: Optional[str] = None
    final_budget_cop: Optional[Decimal] = None
    appropriate: Optional[Decimal] = None
    disponible: Optional[Decimal] = None
    data: Optional[dict[str, Any]] = None

    class Config:
        from_attributes = True


class LineaCreadaOut(BaseModel):

    acquisition_id: Optional[int] = None
    process_number: Optional[int] = None
    detail: Optional[str] = None
    pad_name: Optional[str] = None
    final_budget_cop: Optional[Decimal] = None
    rubro_id: Optional[int] = None
    rubro_largo: Optional[str] = None

    class Config:
        from_attributes = True
