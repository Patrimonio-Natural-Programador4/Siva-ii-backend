from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.database import get_db
from dto.core_categoryDTO import CoreCategoryDTO
from services import CoreCategoryService

router = APIRouter(prefix="/nucleos", tags=["Nucleos"])


@router.get("", response_model=list[CoreCategoryDTO])
def listar(db: Session = Depends(get_db)):
    return CoreCategoryService.listar(db)
