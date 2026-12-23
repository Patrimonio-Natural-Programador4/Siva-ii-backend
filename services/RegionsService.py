import logging
from sqlalchemy.orm import Session

from dto.RegionsDTO import RegionsBase, RegionsCreateBase
from dto.ResponseRequest import ResponseRequest
from entity.regions import Regions
from repository import RegionsRepository


def get_departments(db: Session) -> list[RegionsBase]:
    department = RegionsRepository.listar_departamentos(db)
    return [
        RegionsBase(
            id=int(d.id),
            code=d.code,
            region_id=d.region_id,
            name=d.name,
            description=d.description,
            created_at=d.created_at,
            updated_at=d.updated_at,
            lat=d.lat,
            long=d.long,
        )
        for d in department
    ]


def get_municipalities(db: Session, region_id: int) -> list[RegionsBase]:
    minicipalities = RegionsRepository.municipalities_list(db, region_id)
    return [
        RegionsBase(
            id=int(m.id),
            code=m.code,
            region_id=m.region_id,
            name=m.name,
            description=m.description,
            created_at=m.created_at,
            updated_at=m.updated_at,
            lat=m.lat,
            long=m.long,
        )
        for m in minicipalities
    ]
