import logging
from sqlalchemy.orm import Session
from entity.implementers import Implementers
from exceptions import PruebaCreationError, PruebaNotFoundError
from sqlalchemy import String, cast, or_


def buscar(db: Session, nit: str | None, nombre: str | None) -> list[Implementers]:
    condiciones = []
    if nit:
        condiciones.append(cast(Implementers.identification_number, String) == nit)
    if nombre:
        patron = '%' + nombre.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
        condiciones.extend([
            Implementers.name.ilike(patron, escape='\\'),
            Implementers.acronym.ilike(patron, escape='\\'),
        ])
    return db.query(Implementers).filter(or_(*condiciones)).order_by(Implementers.name).all()


def listar_implementadoras(db: Session) -> list[Implementers]:
    try:
        return db.query(Implementers).order_by(Implementers.name.asc()).all()
    except Exception as e:
        logging.error(f"Failed to list Implementers: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_implementadora_por_id(id: int, db: Session) -> Implementers | None:
    try:
        return db.query(Implementers).filter(Implementers.id == id).first()
    except Exception as e:
        logging.error(f"Failed to get Implementers by id: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_implementadora_por_acronimo(acronymm: str, db: Session) -> Implementers | None:
    try:
        return db.query(Implementers).filter(Implementers.acronym.ilike(acronymm.strip())).first()
    except Exception as e:
        logging.error(f"Failed to get Implementers by name: {str(e)}")
        raise PruebaNotFoundError(str(e))


def crear_implementadora(imp: Implementers, db: Session) -> Implementers:
    try:
        db.add(imp)
        db.commit()
        db.refresh(imp)
        return imp
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to create Implementers: {str(e)}")
        raise PruebaCreationError(str(e))


def actualizar_implementadora(imp: Implementers, db: Session) -> Implementers:
    try:
        db.commit()
        db.refresh(imp)
        return imp
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to update Implementers: {str(e)}")
        raise PruebaCreationError(str(e))