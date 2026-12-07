from sqlalchemy.orm import Session

from entity.acquisitions import Acquisitions
from entity.activities import Activities
from entity.agreement_implementer import AgreementImplementer
from entity.padstatus import PadStatus
from entity.Pidss import Pids
from entity.pillars import Pillars


def obtener_adquisicion_fpn(id: int, db: Session) -> Acquisitions | None:
    return (
        db.query(Acquisitions)
        .join(PadStatus, PadStatus.id == Acquisitions.status_id)
        .filter(
            Acquisitions.id == id,
            Acquisitions.person_id_implementer == 96,
            PadStatus.name == 'Pendiente por Contratar',
        )
        .with_for_update(of=Acquisitions)
        .first()
    )


def listar_aportes(id_estudio: int, db: Session):
    return (
        db.query(
            AgreementImplementer,
            Pids.name.label('pid_name'),
            Pillars.name.label('pillar_name'),
            Activities.code.label('activity_code'),
            Activities.description.label('activity_description'),
            Acquisitions.detail.label('detail'),
        )
        .outerjoin(Pids, Pids.id == AgreementImplementer.pid_id)
        .outerjoin(Activities, Activities.id == AgreementImplementer.activity_id)
        .outerjoin(Pillars, Pillars.id == Activities.pillar_id)
        .outerjoin(Acquisitions, Acquisitions.id == AgreementImplementer.adquisition_id)
        .filter(
            AgreementImplementer.id_previous_studies == id_estudio,
            AgreementImplementer.implementer_id == 96,
            AgreementImplementer.is_temporary.is_(True),
        )
        .order_by(AgreementImplementer.id)
        .all()
    )


def reemplazar_aportes(id_estudio: int, aportes: list[AgreementImplementer], db: Session) -> None:
    db.query(AgreementImplementer).filter(
        AgreementImplementer.id_previous_studies == id_estudio,
        AgreementImplementer.implementer_id == 96,
        AgreementImplementer.is_temporary.is_(True),
        AgreementImplementer.agreement_id.is_(None),
    ).delete(synchronize_session=False)
    db.add_all(aportes)
    db.flush()
