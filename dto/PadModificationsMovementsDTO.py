from decimal import Decimal
from typing import Optional
from pydantic import BaseModel


class PadModificationMovementsBase(BaseModel):
    id: Optional[int] = None
    pad_approval_id: Optional[int] = None
    origin_line: Optional[int] = None  # línea que entrega el dinero
    destination_line: Optional[int] = None  # línea existente que recibe
    destination_mod_line_id: Optional[int] = (
        None  # línea nueva que recibe (id en pad_modification_lines)
    )
    destination_temp_key: Optional[str] = None  # 'NUEVA-1' de esa línea nueva
    quantity_to_assign: Optional[Decimal] = None
    movement_type: Optional[str] = None
    observation: Optional[str] = None
    movement_pad_id: Optional[int] = (
        None  # movimiento creado en movements_pads al aprobar
    )

    class Config:
        from_attributes = True


class MovimientoIn(BaseModel):
    """Un traslado que envía Angular (paso c. Movimientos).
    Las reglas se validan en PadModificationMovementsService.validar_datos()."""

    origin_line: Optional[int] = None
    destination_line: Optional[int] = None  # línea existente de acquisitions
    destination_temp_key: Optional[str] = (
        None  # o línea nueva de esta solicitud ('NUEVA-1')
    )
    quantity_to_assign: Optional[Decimal] = None
    movement_type: Optional[str] = "TRASLADO"
    observation: Optional[str] = None

    class Config:
        from_attributes = True


class MovimientoOut(PadModificationMovementsBase):
    """Un traslado del borrador dentro del detalle de la solicitud."""

    pass
