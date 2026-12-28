from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from fastapi import status

from database.database import DbSession
from dependencies.auth_dependency import get_current_user_oid
from dto.DocumentTypesDTO import DocumentypeCreateBase
from services import PadModificationLinesService

router = APIRouter(
    prefix='/modificacion-lineas-pad',
    tags=['PadModificationLines']
)


@router.get('')
def listar(db: DbSession, user_oid: str = Depends(get_current_user_oid)):
    
    return PadModificationLinesService.listar(db)


#@router.get('/{id}')
#def obtener_programa_por_id(id: int, db: DbSession, user_oid: str = Depends(get_current_user_oid)):
#    docu = DocumentTypesService.obtener_tipo_documento_por_id(id, db)
#    if not programa:
#        raise HTTPException(status_code=404, detail='Programa no encontrado')
#    return programa