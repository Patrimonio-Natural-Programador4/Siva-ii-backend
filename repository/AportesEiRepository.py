from sqlalchemy import text
from sqlalchemy.orm import Session


def listar(id_estudio: int, db: Session):
    return db.execute(text("""
        SELECT ai.id, ai.implementer_id, ai.complementary_value,
               i.name, i.acronym, CAST(i.identification_number AS VARCHAR) AS identification_number
        FROM agreement_implementer ai
        JOIN implementers i ON i.id = ai.implementer_id
        WHERE ai.id_previous_studies = :id_estudio
          AND ai.agreement_id IS NULL AND ai.is_temporary = true
          AND ai.pid_id IS NULL AND ai.activity_id IS NULL AND ai.adquisition_id IS NULL
        ORDER BY ai.id
    """), {'id_estudio': id_estudio}).mappings().all()


def reemplazar(id_estudio: int, aportes: list[dict], db: Session) -> None:
    db.execute(text("""
        DELETE FROM agreement_implementer
        WHERE id_previous_studies = :id_estudio
          AND agreement_id IS NULL AND is_temporary = true
          AND pid_id IS NULL AND activity_id IS NULL AND adquisition_id IS NULL
    """), {'id_estudio': id_estudio})
    for aporte in aportes:
        db.execute(text("""
            INSERT INTO agreement_implementer (
                agreement_id, implementer_id, is_leading, label, complementary_value,
                id_previous_studies, pid_id, activity_id, adquisition_id, is_temporary
            ) VALUES (
                NULL, :implementer_id, NULL, NULL, :complementary_value,
                :id_estudio, NULL, NULL, NULL, true
            )
        """), {**aporte, 'id_estudio': id_estudio})
