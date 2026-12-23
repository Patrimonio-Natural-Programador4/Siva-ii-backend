from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from fastapi import status

from database.database import DbSession
from dependencies.auth_dependency import get_current_user_oid
from dto.RegionsDTO import RegionsCreateBase, RegionsBase
from services import RegionsService

router = APIRouter(prefix="/regiones", tags=["Regiones"])


@router.get("/departamentos")
def departments_list(db: DbSession, user_oid: str = Depends(get_current_user_oid)):
    return RegionsService.get_departments(db)


@router.get("/municipios/{region_id}")
def munipalities_list(
    region_id: int, db: DbSession, user_oid: str = Depends(get_current_user_oid)
):
    return RegionsService.get_municipalities(db, region_id)
