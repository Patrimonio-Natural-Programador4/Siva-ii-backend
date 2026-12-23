from sqlalchemy.orm import Session

from entity.core_category import CoreCategory


def listar(db: Session) -> list[CoreCategory]:
    return db.query(CoreCategory).order_by(CoreCategory.core_name).all()
