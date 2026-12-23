from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.database import get_db
from dto.agreement_coreDTO import AgreementCoreDTO
from services import AgreementCoreService

router = APIRouter(prefix="/acuerdos-core", tags=["Acuerdos Core"])


@router.get(
    "/estudio-previo/{previous_studies_id}", response_model=list[AgreementCoreDTO]
)
def obtener_por_estudio_previo(previous_studies_id: int, db: Session = Depends(get_db)):
    return AgreementCoreService.obtener(previous_studies_id, db)
