import logging
from sqlalchemy.orm import Session

from dto.DocumentTypesDTO import DocumentypesBase, DocumentypeCreateBase
from dto.ResponseRequest import ResponseRequest
from entity.programs import Programs
from repository import PadApprovalStatesRepository


def listar(db: Session) -> list[DocumentypesBase]:
    padAproval = PadApprovalStatesRepository.listar(db)
    return [
        DocumentypesBase(id=int(p.id),state=p.state)
        for p in padAproval
    ]


