from collections import defaultdict
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from dto.PadModificationsMovementsDTO import MovimientoIn, MovimientoOut
from entity.pad_modification_lines import PadModificationLines
from repository import PadApprovalRepository, PadModificationsMovementsRepository
from entity.pad_modifications_movements import PadModificationMovements


def validar_datos(movimientos: list[MovimientoIn]) -> None:

    for i, m in enumerate(movimientos, start=1):
        if not m.origin_line:
            raise HTTPException(400, f"El movimiento {i} no tiene línea de origen.")
        if (m.destination_line is None) == (m.destination_temp_key is None):
            raise HTTPException(
                400,
                f"El movimiento {i} debe tener exactamente un destino: "
                f"una línea existente o una línea nueva.",
            )
        if m.destination_line is not None and m.destination_line == m.origin_line:
            raise HTTPException(
                400,
                f"En el movimiento {i} la línea origen y destino no pueden ser la misma.",
            )
        if m.quantity_to_assign is None or m.quantity_to_assign <= 0:
            raise HTTPException(
                400, f"En el movimiento {i} el valor debe ser mayor que 0."
            )
        if not (m.movement_type or "").strip():
            raise HTTPException(
                400, f"En el movimiento {i} falta el tipo de movimiento."
            )
        if len(m.movement_type) > 30:
            raise HTTPException(
                400, f"En el movimiento {i} el tipo supera 30 caracteres."
            )


def validar_saldo(movimientos: list[MovimientoIn], lineas: dict[int, dict]) -> None:

    salidas: dict[int, Decimal] = defaultdict(Decimal)
    for m in movimientos:
        salidas[m.origin_line] += m.quantity_to_assign
    for origen, total in salidas.items():
        disp = Decimal(lineas[origen]["disponible"])
        if total > disp:
            raise HTTPException(
                400,
                f"La línea {origen} no tiene saldo suficiente "
                f"(por apropiar {disp:,.2f}, solicitado {total:,.2f}).",
            )


def guardar(
    pad_approval_id: int,
    movimientos: list[MovimientoIn],
    key_to_id: dict[str, int],
    db: Session,
) -> None:

    for m in movimientos:
        PadModificationsMovementsRepository.agregar(
            PadModificationMovements(
                pad_approval_id=pad_approval_id,
                origin_line=m.origin_line,
                destination_line=m.destination_line,
                destination_mod_line_id=(
                    key_to_id[m.destination_temp_key]
                    if m.destination_temp_key
                    else None
                ),
                quantity_to_assign=m.quantity_to_assign,
                movement_type=m.movement_type.strip(),
                observation=m.observation,
            ),
            db,
        )


def a_salida(approval) -> list[MovimientoOut]:

    id_to_key = {l.id: l.temp_key for l in approval.lines}
    salida = []
    for m in approval.movements:
        mo = MovimientoOut.model_validate(m)
        mo.destination_temp_key = id_to_key.get(m.destination_mod_line_id)
        salida.append(mo)
    return salida


def listar_por_solicitud(guid: UUID, db: Session) -> list[MovimientoOut]:
    """Traslados de una solicitud (GET /modificaciones-pad/{guid}/movimientos)."""
    approval = PadApprovalRepository.obtener_por_guid(str(guid), db)
    if not approval:
        raise HTTPException(404, "Solicitud no encontrada.")
    return a_salida(approval)
