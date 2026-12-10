import logging

from sqlalchemy.orm import Session

from entity.agreement_implementer import AgreementImplementer
from entity.agreement_implementer_execution import AgreementImplementerExecution
from exceptions import PruebaCreationError, PruebaNotFoundError


def listar(id_estudio: int, db: Session):
    try:
        return (
            db.query(AgreementImplementerExecution, AgreementImplementer.adquisition_id)
            .outerjoin(AgreementImplementer, AgreementImplementer.id == AgreementImplementerExecution.id_agreement_implementer)
            .filter(
                AgreementImplementerExecution.id_previous_studies == id_estudio,
                AgreementImplementerExecution.id_agreetment.is_(None),
            )
            .order_by(AgreementImplementerExecution.id_execution).all()
        )
    except Exception as e:
        logging.error(f"Failed to list contribution executions: {str(e)}")
        raise PruebaNotFoundError(str(e))


def reemplazar(id_estudio: int, registros: list[AgreementImplementerExecution], db: Session) -> None:
    try:
        db.query(AgreementImplementerExecution).filter(
            AgreementImplementerExecution.id_previous_studies == id_estudio,
            AgreementImplementerExecution.id_agreetment.is_(None),
        ).delete(synchronize_session="fetch")
        for registro in registros:
            db.add(registro)
        db.flush()
        for registro in registros:
            db.refresh(registro)
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to save contribution executions: {str(e)}")
        raise PruebaCreationError(str(e))
