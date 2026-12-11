from sqlalchemy.orm import Session

from dto.AportesEiDTO import AporteEiBase, AporteEiCreate
from entity.agreement_implementer import AgreementImplementer
from repository import AportesEiRepository, ImplementersRepository


def obtener(id_estudio: int, db: Session) -> list[AporteEiBase]:
    return [
        AporteEiBase(
            id=aporte.id,
            implementer_id=aporte.implementer_id,
            complementary_value=aporte.complementary_value,
            name=aporte.implementer.name,
            acronym=aporte.implementer.acronym,
            identification_number=(
                str(aporte.implementer.identification_number)
                if aporte.implementer.identification_number is not None else None
            ),
        )
        for aporte in AportesEiRepository.listar(id_estudio, db)
    ]


def guardar(id_estudio: int, aportes: list[AporteEiCreate], db: Session) -> None:
    """Participa en la transaccion del estudio previo, sin confirmar por separado."""
    ids = set()
    for aporte in aportes:
        if aporte.implementer_id in ids:
            raise ValueError('La entidad ya tiene un aporte EI agregado')
        ids.add(aporte.implementer_id)
        if not ImplementersRepository.obtener_implementadora_por_id(aporte.implementer_id, db):
            raise ValueError('La entidad seleccionada para el aporte EI no existe')
    registros = [
        AgreementImplementer(
            agreement_id=None,
            implementer_id=aporte.implementer_id,
            is_leading=None,
            label=None,
            complementary_value=aporte.complementary_value,
            id_previous_studies=id_estudio,
            pid_id=None,
            activity_id=None,
            adquisition_id=None,
            is_temporary=True,
        )
        for aporte in aportes
    ]
    AportesEiRepository.reemplazar(id_estudio, registros, db, confirmar=False)
