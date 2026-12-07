import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dto.ImplementersDto import ImplementerBase, ImplementerCreateBase
from dto.ResponseRequest import ResponseRequest
from entity.implementers import Implementers
from repository import ImplementersRepository


def _dto(implementadora: Implementers) -> ImplementerBase:
    fields = {name: getattr(implementadora, name) for name in ImplementerCreateBase.model_fields}
    return ImplementerBase(
        id=implementadora.id,
        **fields,
        implementer_type_name=implementadora.implementer_type.name if implementadora.implementer_type else None,
        created_at=implementadora.created_at,
        updated_at=implementadora.updated_at,
    )


def listar_implementadoras(db: Session) -> list[ImplementerBase]:
    return [_dto(item) for item in ImplementersRepository.listar_implementadoras(db)]


def obtener_implementadora_por_id(id: int, db: Session) -> ImplementerBase | None:
    item = ImplementersRepository.obtener_implemntadora_por_id(id, db)
    return _dto(item) if item else None


def _guardar(payload: ImplementerCreateBase, db: Session, implementadora: Implementers | None = None) -> ResponseRequest:
    values = payload.model_dump()
    values['name'] = values['name'].strip()
    values['acronym'] = values['acronym'].strip()
    if not values['name'] or not values['acronym']:
        return ResponseRequest(mensaje='El nombre y el acrónimo son obligatorios', solicitud_exitosa=False)

    existente = ImplementersRepository.obtener_implemntadora_por_acronimo(values['acronym'], db)
    if existente and (implementadora is None or existente.id != implementadora.id):
        return ResponseRequest(mensaje='Ya existe una implementadora con ese acrónimo', solicitud_exitosa=False)

    is_new = implementadora is None
    if is_new:
        implementadora = Implementers()
    for field, value in values.items():
        setattr(implementadora, field, value)
    try:
        saved = ImplementersRepository.guardar_implementadora(implementadora, db)
    except IntegrityError:
        logging.exception("Error de integridad al guardar la implementadora")
        return ResponseRequest(mensaje='No se pudo guardar: verifique los tipos seleccionados y que el nombre, acrónimo y número de identificación no estén duplicados', solicitud_exitosa=False)
    return ResponseRequest(mensaje='Implementadora creada exitosamente' if is_new else 'Implementadora actualizada exitosamente', identity=int(saved.id), solicitud_exitosa=True)


def crear_implementadora(payload: ImplementerCreateBase, db: Session) -> ResponseRequest:
    return _guardar(payload, db)


def actualizar_implementadora(id: int, payload: ImplementerCreateBase, db: Session) -> ResponseRequest:
    implementadora = ImplementersRepository.obtener_implemntadora_por_id(id, db)
    if not implementadora:
        return ResponseRequest(mensaje='Implementadora no encontrada', solicitud_exitosa=False)
    return _guardar(payload, db, implementadora)
