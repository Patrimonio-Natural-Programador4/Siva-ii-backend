from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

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
    return db.query(Implementers).options(joinedload(Implementers.implementer_type)).order_by(Implementers.name.asc()).all()


def obtener_implemntadora_por_id(id: int, db: Session) -> Implementers | None:
    return db.query(Implementers).options(joinedload(Implementers.implementer_type)).filter(Implementers.id == id).first()


def obtener_implemntadora_por_acronimo(acronym: str, db: Session) -> Implementers | None:
    return db.query(Implementers).filter(func.lower(Implementers.acronym) == acronym.strip().lower()).first()


def guardar_implementadora(implementadora: Implementers, db: Session) -> Implementers:
    try:
        db.add(implementadora)
        db.commit()
        db.refresh(implementadora)
        return implementadora
    except Exception:
        db.rollback()
        raise
