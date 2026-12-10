import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dto.ImplementersDto import ImplementerBase, ImplementerCreateBase, ImplementerSearchResult
from dto.ResponseRequest import ResponseRequest
from entity.implementers import Implementers
from repository import ImplementersRepository


def buscar(db: Session, nit: str | None, nombre: str | None) -> list[ImplementerSearchResult]:
    return [
        ImplementerSearchResult(
            id=item.id, name=item.name, acronym=item.acronym,
            identification_number=str(item.identification_number) if item.identification_number is not None else None,
        )
        for item in ImplementersRepository.buscar(db, nit, nombre)
    ]


def listar_implementadoras(db: Session) -> list[ImplementerBase]:
    implementadoras = ImplementersRepository.listar_implementadoras(db)
    return [
        ImplementerBase(
            id=int(p.id),
            acronym=p.acronym,
            identification_type=p.identification_type,
            type_id=p.type_id,
            implementer_type_name=p.implementer_type.name if p.implementer_type else None, 
        )
        for p in implementadoras
    ]


def obtener_implementadora_por_id(id: int, db: Session) -> ImplementerBase | None:
    implementadora = ImplementersRepository.obtener_implemntadora_por_id(id, db)
    if not implementadora:
        return None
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
    try:
        if not (payload.name or '').strip() or not (payload.acronym or '').strip() or not payload.identification_type:
            return ResponseRequest(mensaje='El nombre, acrónimo y tipo de identificación son obligatorios', solicitud_exitosa=False)
        existente = ImplementersRepository.obtener_implemntadora_por_acronimo(payload.acronym, db)
        if existente:
            return ResponseRequest(mensaje='Ya existe una implementadora con ese acrónimo', solicitud_exitosa=False)

        values = payload.model_dump(exclude={'id', 'created_at', 'updated_at'})
        values['name'] = payload.name.strip()
        values['acronym'] = payload.acronym.strip()
        nuevo = Implementers(**values)
        creado = ImplementersRepository.crear_implementadora(nuevo, db)
        return ResponseRequest(mensaje='implementadora creado exitosamente', identity=int(creado.id), solicitud_exitosa=True)
    except Exception as e:
        logging.error(f"Error creating implementadora: {str(e)}")
        return ResponseRequest(mensaje='Error al crear el implementadora', solicitud_exitosa=False)


def actualizar_implementadora(id: int, payload: ImplementerCreateBase, db: Session) -> ResponseRequest:
    implementadora = ImplementersRepository.obtener_implemntadora_por_id(id, db)
    if not implementadora:
        return ResponseRequest(mensaje='Implementadora no encontrada', solicitud_exitosa=False)
    return _guardar(payload, db, implementadora)
