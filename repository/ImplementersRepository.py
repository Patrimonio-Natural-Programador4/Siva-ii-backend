from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from entity.implementers import Implementers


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
