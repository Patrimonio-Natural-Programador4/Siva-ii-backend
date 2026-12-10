import logging

from sqlalchemy.orm import Session

from entity.acquisitions import Acquisitions
from entity.activities import Activities
from entity.agreement_implementer import AgreementImplementer
from entity.padstatus import PadStatus
from entity.Pidss import Pids
from entity.pillars import Pillars
from exceptions import PruebaCreationError, PruebaNotFoundError


def obtener_adquisicion_fpn(id_adquisicion: int, db: Session) -> Acquisitions | None:
    try:
        return (
            db.query(Acquisitions)
            .join(PadStatus, PadStatus.id == Acquisitions.status_id)
            .filter(
                Acquisitions.id == id_adquisicion,
                Acquisitions.person_id_implementer == 96,
                PadStatus.name == 'Pendiente por Contratar',
            )
            .with_for_update(of=Acquisitions)
            .first()
        )
    except Exception as e:
        logging.error(f"Failed to get FPN acquisition: {str(e)}")
        raise PruebaNotFoundError(str(e))


def listar_aportes(id_estudio: int, db: Session):
    try:
        return (
            db.query(
                AgreementImplementer, Pids.name, Pillars.name,
                Activities.code, Activities.description, Acquisitions.detail,
            )
            .outerjoin(Pids, Pids.id == AgreementImplementer.pid_id)
            .outerjoin(Activities, Activities.id == AgreementImplementer.activity_id)
            .outerjoin(Pillars, Pillars.id == Activities.pillar_id)
            .outerjoin(Acquisitions, Acquisitions.id == AgreementImplementer.adquisition_id)
            .filter(
                AgreementImplementer.id_previous_studies == id_estudio,
                AgreementImplementer.implementer_id == 96,
                AgreementImplementer.agreement_id.is_(None),
                AgreementImplementer.is_temporary.is_(True),
                AgreementImplementer.adquisition_id.is_not(None),
            )
            .order_by(AgreementImplementer.id).all()
        )
    except Exception as e:
        logging.error(f"Failed to list FPN contributions: {str(e)}")
        raise PruebaNotFoundError(str(e))


def guardar_aportes(
    registros: list[AgreementImplementer], eliminados: list[AgreementImplementer], db: Session,
) -> None:
    """Conserva las identidades de los aportes y participa en la transaccion del estudio."""
    try:
        for registro in eliminados:
            db.delete(registro)
        for registro in registros:
            db.add(registro)
        db.flush()
        for registro in registros:
            db.refresh(registro)
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to save FPN contributions: {str(e)}")
        raise PruebaCreationError(str(e))
