import logging
from sqlalchemy.orm import Session
from entity.pad_modifications_movements import PadModificationMovements
from exceptions import PruebaCreationError, PruebaNotFoundError


def agregar(
    movimiento: PadModificationMovements, db: Session
) -> PadModificationMovements:

    try:
        db.add(movimiento)
        db.flush()
        return movimiento
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to create PadModificationMovements: {str(e)}")
        raise PruebaCreationError(str(e))


def eliminar_por_solicitud(pad_approval_id: int, db: Session) -> None:
    try:
        db.query(PadModificationMovements).filter(
            PadModificationMovements.pad_approval_id == pad_approval_id
        ).delete()
    except Exception as e:
        logging.error(f"Failed to delete PadModificationMovements: {str(e)}")
        raise PruebaNotFoundError(str(e))


def listar_por_solicitud(
    pad_approval_id: int, db: Session
) -> list[PadModificationMovements]:
    try:
        return (
            db.query(PadModificationMovements)
            .filter(PadModificationMovements.pad_approval_id == pad_approval_id)
            .order_by(PadModificationMovements.id.asc())
            .all()
        )
    except Exception as e:
        logging.error(f"Failed to list PadModificationMovements: {str(e)}")
        raise PruebaNotFoundError(str(e))
