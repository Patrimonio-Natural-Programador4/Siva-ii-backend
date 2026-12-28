from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from entity.acquisitions import Acquisitions
from entity.activities import Activities
from entity.agreement_stages import AgreementStages
from entity.agreement_types import AgreementTypes
from entity.agreements import Agreements
from entity.capacity_assessments import CapacityAssessments
from entity.disbursement import Disbursement
from entity.disbursement_products import DisbursementProducts
from entity.disbursement_state import DisbursementState
from entity.agreements_products import AgreementsProducts
from entity.Pidss import Pids
from entity.pillars import Pillars
from entity.previous_studies import PreviousStudies


def _pid_agreement(id_pid):
    return or_(
        select(CapacityAssessments.id).join(
            PreviousStudies, PreviousStudies.capacity_assessment_id == CapacityAssessments.id
        ).where(
            PreviousStudies.id == Agreements.prevou_study_id,
            CapacityAssessments.pid_id == id_pid,
        ).exists(),
        select(Acquisitions.id).where(
            Acquisitions.agreement_id == Agreements.id, Acquisitions.pid_id == id_pid
        ).exists(),
    )


def _opciones(db, consulta):
    return [dict(id=fila[0], nombre=fila[1]) for fila in db.execute(consulta).all()]


def filtros(db):
    pids = select(Pids.id, Pids.name).where(or_(
        select(CapacityAssessments.id).join(
            PreviousStudies, PreviousStudies.capacity_assessment_id == CapacityAssessments.id
        ).join(Agreements, Agreements.prevou_study_id == PreviousStudies.id).where(
            CapacityAssessments.pid_id == Pids.id
        ).exists(),
        select(Acquisitions.id).where(
            Acquisitions.pid_id == Pids.id, Acquisitions.agreement_id.is_not(None)
        ).exists(),
    )).order_by(Pids.name)
    return {
        "pilares": _opciones(db, select(Pillars.id, Pillars.name).where(
            select(Agreements.id).where(Agreements.pillar_id == Pillars.id).exists()
        ).order_by(Pillars.name)),
        "actividades": _opciones(db, select(Activities.id, Activities.code).where(
            select(Acquisitions.id).where(
                Acquisitions.activity_id == Activities.id, Acquisitions.agreement_id.is_not(None)
            ).exists()
        ).order_by(Activities.code)),
        "pids": _opciones(db, pids),
        "tipos": _opciones(db, select(AgreementTypes.id, AgreementTypes.name).where(
            select(Agreements.id).where(Agreements.agreement_type_id == AgreementTypes.id).exists()
        ).order_by(AgreementTypes.name)),
    }


def acuerdos(db: Session, pilar_id=None, actividad_id=None, pid_id=None, tipo_id=None):
    consulta = select(
        Agreements.id, Agreements.guid, Agreements.code, Agreements.name, Agreements.value,
        Agreements.total_value, Agreements.executed_value, Agreements.financial_progress,
        Agreements.is_currency_usd,
        Agreements.signature_date, Agreements.signature_fpn, Agreements.signature_ei,
        Agreements.request_date, Agreements.finish_date, Agreements.final_date,
        Agreements.time_limit, AgreementTypes.name.label("tipo"), AgreementStages.name.label("estado"),
        AgreementStages.id.label("estado_id"), AgreementStages.color.label("color"),
    ).outerjoin(AgreementTypes, AgreementTypes.id == Agreements.agreement_type_id).outerjoin(
        AgreementStages, AgreementStages.id == Agreements.agreement_stage_id
    )
    if pilar_id is not None:
        consulta = consulta.where(Agreements.pillar_id == pilar_id)
    if tipo_id is not None:
        consulta = consulta.where(Agreements.agreement_type_id == tipo_id)
    if actividad_id is not None:
        consulta = consulta.where(select(Acquisitions.id).where(
            Acquisitions.agreement_id == Agreements.id, Acquisitions.activity_id == actividad_id
        ).exists())
    if pid_id is not None:
        consulta = consulta.where(_pid_agreement(pid_id))
    return db.execute(consulta.order_by(Agreements.code, Agreements.id)).mappings().all()


def desembolsos(db: Session, ids: list[int]):
    if not ids:
        return []
    productos = select(DisbursementProducts.disbursement_id).join(
        AgreementsProducts, AgreementsProducts.id == DisbursementProducts.product_id
    ).where(AgreementsProducts.id_agreement.in_(ids))
    consulta = select(
        Disbursement.id, Disbursement.agreement_id, Disbursement.number_disbursement,
        Disbursement.scheduled_date, Disbursement.value, Disbursement.disbursement_date,
        DisbursementState.name.label("estado"),
    ).outerjoin(DisbursementState, DisbursementState.id == Disbursement.state_id).where(
        or_(Disbursement.agreement_id.in_(ids), Disbursement.id.in_(productos))
    )
    return db.execute(consulta.order_by(Disbursement.scheduled_date, Disbursement.id)).mappings().all()


def acuerdos_desembolso(db: Session, ids: list[int]):
    if not ids:
        return {}
    consulta = select(DisbursementProducts.disbursement_id, AgreementsProducts.id_agreement).join(
        AgreementsProducts, AgreementsProducts.id == DisbursementProducts.product_id
    ).where(DisbursementProducts.disbursement_id.in_(ids)).distinct()
    relaciones = {}
    for desembolso_id, acuerdo_id in db.execute(consulta).all():
        relaciones.setdefault(desembolso_id, []).append(acuerdo_id)
    return relaciones
