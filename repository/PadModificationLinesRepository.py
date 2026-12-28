import logging
from sqlalchemy.orm import Session
from entity.pad_modification_lines import PadModificationLines
from exceptions import PruebaCreationError, PruebaNotFoundError


def listar(db: Session) -> list[PadModificationLines]:
    try:
        return db.query(PadModificationLines).order_by(PadModificationLines.operation.asc()).all()
    except Exception as e:
        logging.error(f"Failed to list PadModificationLines: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_por_id(id: int, db: Session) -> PadModificationLines | None:
    try:
        return db.query(PadModificationLines).filter(PadModificationLines.id == id).first()
    except Exception as e:
        logging.error(f"Failed to get dosuments_types by id: {str(e)}")
        raise PruebaNotFoundError(str(e))
