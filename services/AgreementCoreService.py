from sqlalchemy.orm import Session

from dto.agreement_coreDTO import AgreementCoreDTO
from entity.agreements_core import AgreementCore


def obtener(previous_studies_id: int, db: Session) -> list[AgreementCoreDTO]:
    filas = (
        db.query(AgreementCore).filter_by(previous_studies_id=previous_studies_id).all()
    )
    return [
        AgreementCoreDTO(
            agreement_id=f.agreement_id,
            core_category_id=f.core_id,
            previous_studies_id=f.previous_studies_id,
            porcentages_core=float(f.porcentages_core),
            created_at=f.created_at,
            updated_at=f.updated_at,
        )
        for f in filas
        if f.porcentages_core is not None
    ]


def guardar(
    previous_studies_id: int,
    agreement_id: int,
    cores: list[AgreementCoreDTO] | None,
    db: Session,
) -> None:
    if cores is None:  # no se envió: no tocar
        return

    if cores:
        ids = [c.core_category_id for c in cores]
        if len(ids) != len(set(ids)):
            raise ValueError("Hay núcleos repetidos")

    db.query(AgreementCore).filter_by(agreement_id=agreement_id).delete()
    db.add_all(
        AgreementCore(
            agreement_id=agreement_id,
            previous_studies_id=previous_studies_id,
            core_id=c.core_category_id,
            porcentages_core=c.porcentages_core,
        )
        for c in cores
    )
