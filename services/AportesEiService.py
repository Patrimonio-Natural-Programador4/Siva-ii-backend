from sqlalchemy.orm import Session

from dto.AportesEiDTO import AporteEiBase, AporteEiCreate
from repository import AportesEiRepository, ImplementersRepository


def obtener(id_estudio: int, db: Session) -> list[AporteEiBase]:
    return [AporteEiBase.model_validate(row) for row in AportesEiRepository.listar(id_estudio, db)]


def guardar(id_estudio: int, aportes: list[AporteEiCreate], db: Session) -> None:
    """Participa en la transaccion del estudio previo, sin confirmar por separado."""
    ids = set()
    for aporte in aportes:
        if aporte.implementer_id in ids:
            raise ValueError('La entidad ya tiene un aporte EI agregado')
        ids.add(aporte.implementer_id)
        if not ImplementersRepository.obtener_implemntadora_por_id(aporte.implementer_id, db):
            raise ValueError('La entidad seleccionada para el aporte EI no existe')
    AportesEiRepository.reemplazar(id_estudio, [aporte.model_dump() for aporte in aportes], db)
