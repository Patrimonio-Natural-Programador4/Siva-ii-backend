from typing import Optional
from pydantic import BaseModel
from datetime import datetime
from uuid import UUID
from dto.PadModificationsLinesDTO import LineaEditadaIn, LineaNuevaIn, LineaOut

from dto.PadModificationsMovementsDTO import MovimientoIn, MovimientoOut


class PadApprovalBase(BaseModel):

    id: Optional[int] = None
    guid: Optional[UUID] = None
    code: Optional[str] = None
    program_id: Optional[int] = None
    program_name: Optional[str] = None
    pad_status_id: Optional[int] = None
    has_create_line: Optional[bool] = None
    has_edit_line: Optional[bool] = None
    has_movements: Optional[bool] = None
    justification: Optional[str] = None
    state_id: Optional[int] = None
    state: Optional[str] = None
    approval_request_id: Optional[int] = None
    applied_at: Optional[datetime] = None
    user_session: Optional[int] = None
    created_at: Optional[datetime] = None
    lineas: list[LineaOut] | None = None
    movimientos: list[MovimientoOut] | None = None
    editable: Optional[bool] = None

    class Config:
        from_attributes = True


class PadApprovalCreate(BaseModel):

    id: Optional[int] = None
    guid: Optional[UUID] = None
    program_id: Optional[int] = None
    pad_status_id: Optional[int] = None
    justification: Optional[str] = None
    has_create_line: Optional[bool] = False
    has_edit_line: Optional[bool] = False
    has_movements: Optional[bool] = False
    lineas_nuevas: list[LineaNuevaIn] | None = None
    lineas_editadas: list[LineaEditadaIn] | None = None


# movimientos: list[MovimientoIn] | None = None


class PadApprovalListDTO(BaseModel):

    id: Optional[int] = None
    guid: Optional[UUID] = None
    code: Optional[str] = None
    operaciones: Optional[str] = None  # "Crear línea, Movimientos"
    justification: Optional[str] = None
    state_id: Optional[int] = None
    state: Optional[str] = None
    program_id: Optional[int] = None
    program_name: Optional[str] = None
    approval_request_id: Optional[int] = None
    approval_status_id: Optional[int] = None
    current_step: Optional[int] = None
    total_lineas_nuevas: Optional[int] = None
    total_lineas_editadas: Optional[int] = None
    total_movimientos: Optional[int] = None
    lineas_sin_rubro: Optional[int] = None
    applied_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    total_count: Optional[int] = None  # total de registros, para la paginación

    class Config:
        from_attributes = True


class Opcion(BaseModel):
    id: Optional[int] = None
    nombre: Optional[str] = None

    class Config:
        from_attributes = True


class CatalogosOut(BaseModel):

    programas: list[Opcion] | None = None
    estados_pad: list[Opcion] | None = None  # padstatus
    pids: list[Opcion] | None = None
    actividades: list[Opcion] | None = None
    categorias_gasto: list[Opcion] | None = None
    tipos_compra: list[Opcion] | None = None
    categorias_generales: list[Opcion] | None = None
    implementadoras: list[Opcion] | None = None
    rubros: list[Opcion] | None = None
