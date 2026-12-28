from fastapi import APIRouter, Depends

from database.database import DbSession
from dependencies.auth_dependency import get_current_user_oid
from dto.PadModificationsLinesDTO import LineaPadOption
from services import PadModificationLinesService

router = APIRouter(prefix="/modificaciones-pad", tags=["Modificación PAD"])


@router.get("/lineas", response_model=list[LineaPadOption])
def lineas(db: DbSession, user_oid: str = Depends(get_current_user_oid)):
    """Líneas del PAD para los selectores de editar, origen y destino."""
    return PadModificationLinesService.listar_disponibles(db)
