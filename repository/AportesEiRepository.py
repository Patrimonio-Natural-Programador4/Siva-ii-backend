import logging

from sqlalchemy.orm import Query, Session, joinedload

from entity.agreement_implementer import AgreementImplementer
from exceptions import PruebaCreationError, PruebaNotFoundError


def _aportes_del_estudio(id_estudio: int, db: Session) -> Query[AgreementImplementer]:
    return db.query(AgreementImplementer).filter(
        AgreementImplementer.id_previous_studies == id_estudio,
        AgreementImplementer.agreement_id.is_(None),
        AgreementImplementer.is_temporary.is_(True),
        AgreementImplementer.pid_id.is_(None),
        AgreementImplementer.activity_id.is_(None),
        AgreementImplementer.adquisition_id.is_(None),
    )


def listar(id_estudio: int, db: Session) -> list[AgreementImplementer]:
    try:
        return (
            _aportes_del_estudio(id_estudio, db)
            .options(joinedload(AgreementImplementer.implementer, innerjoin=True))
            .order_by(AgreementImplementer.id)
            .all()
        )
    except Exception as e:
        logging.error(f"Failed to list Aportes EI: {str(e)}")
        raise PruebaNotFoundError(str(e))


def reemplazar(
    id_estudio: int,
    aportes: list[AgreementImplementer],
    db: Session,
    confirmar: bool = True,
) -> list[AgreementImplementer]:
    """Usar confirmar=False para participar en la transaccion del estudio previo."""
    try:
        _aportes_del_estudio(id_estudio, db).delete(synchronize_session="fetch")
        for aporte in aportes:
            db.add(aporte)
        if confirmar:
            db.commit()
        else:
            db.flush()
        for aporte in aportes:
            db.refresh(aporte)
        return aportes
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to replace Aportes EI: {str(e)}")
        raise PruebaCreationError(str(e))
