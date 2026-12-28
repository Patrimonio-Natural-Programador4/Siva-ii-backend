import logging
from sqlalchemy.orm import Session

from dto.pad_modification_lines import PadApprovalStatesBase
from dto.ResponseRequest import ResponseRequest
from entity.programs import Programs
from repository import PadModificationLinesRepository


def listar(db: Session) -> list[PadApprovalStatesBase]:
    padAproval = PadModificationLinesRepository.listar(db)
    return [
        PadApprovalStatesBase(
            id=int(p.id),
            operation=p.operation,
            temp_key=p.temp_key,
            acquisition_id=p.acquisition_id,
            observation=p.observation,
            data_before=p.data_before,
            data_after=p.data_after,
            
            )
        for p in padAproval
    ]


