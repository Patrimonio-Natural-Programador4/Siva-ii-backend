from uuid import UUID

from fastapi import APIRouter, Depends

from database.database import DbSession
from dependencies.auth_dependency import get_current_user_oid
from dto.PadModificationsMovementsDTO import MovimientoOut
from services import PadModificationsMovementsService

router = APIRouter(prefix="/modificaciones-pad", tags=["Modificación PAD"])


@router.get("/{guid:uuid}/movimientos", response_model=list[MovimientoOut])
def movimientos(
    guid: UUID, db: DbSession, user_oid: str = Depends(get_current_user_oid)
):
    """Traslados de una solicitud, con el temp_key de la línea nueva de destino."""
    return PadModificationsMovementsService.listar_por_solicitud(guid, db)
