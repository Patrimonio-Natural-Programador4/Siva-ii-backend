import logging
from sqlalchemy.orm import Session
from entity.pad_approval_states import PadApprovalStates
from exceptions import PruebaCreationError, PruebaNotFoundError


def listar(db: Session) -> list[PadApprovalStates]:
    try:
        return db.query(PadApprovalStates).order_by(PadApprovalStates.state.asc()).all()
    except Exception as e:
        logging.error(f"Failed to list PadApprovalStates: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_por_id(id: int, db: Session) -> PadApprovalStates | None:
    try:
        return db.query(PadApprovalStates).filter(PadApprovalStates.id == id).first()
    except Exception as e:
        logging.error(f"Failed to get dosuments_types by id: {str(e)}")
        raise PruebaNotFoundError(str(e))
