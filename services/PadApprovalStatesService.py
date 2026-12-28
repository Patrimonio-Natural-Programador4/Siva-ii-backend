import logging
from sqlalchemy.orm import Session

from dto.PadApprovalStatesDTO import PadApprovalStatesBase
from dto.ResponseRequest import ResponseRequest
from entity.programs import Programs
from repository import PadApprovalStatesRepository


def listar(db: Session) -> list[PadApprovalStatesBase]:
    padAproval = PadApprovalStatesRepository.listar(db)
    return [
        PadApprovalStatesBase(id=int(p.id),state=p.state)
        for p in padAproval
    ]


