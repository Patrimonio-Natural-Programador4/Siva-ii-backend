import logging
from sqlalchemy.orm import Session
from sqlalchemy import text
from entity.pad_modification_lines import PadModificationLines
from exceptions import PruebaCreationError, PruebaNotFoundError

EDITABLE_FIELDS = (
    "description",
    "detail",
    "observations",
    "pid_id",
    "activity_id",
    "expense_category_id",
    "purchase_type_id",
    "general_cat_id",
    "rubro_id",
    "kfw_id",
    "contracts_qty",
    "person_id_implementer",
    "person_id_executer",
)


def agregar(linea: PadModificationLines, db: Session) -> PadModificationLines:

    try:
        db.add(linea)
        db.flush()
        return linea
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to create PadModificationLines: {str(e)}")
        raise PruebaCreationError(str(e))


def eliminar_por_solicitud(pad_approval_id: int, db: Session) -> None:
    try:
        db.query(PadModificationLines).filter(
            PadModificationLines.pad_approval_id == pad_approval_id
        ).delete()
    except Exception as e:
        logging.error(f"Failed to delete PadModificationLines: {str(e)}")
        raise PruebaNotFoundError(str(e))


def lineas_disponibles(db: Session) -> list[dict]:

    try:
        cols = ", ".join(f"a.{c}" for c in EDITABLE_FIELDS)
        return [dict(r) for r in db.execute(text(f"""
            SELECT a.id, a.process_number, a.code,
                   p.pad     AS pad_name,
                   act.code  AS activity_code,
                   ru.rubros AS rubro_largo,
                   ru.json_rubros->0->'rubros'->>EXTRACT(YEAR FROM now())::int::text AS rubro_corto,
                   COALESCE(a.final_budget_cop, 0) AS final_budget_cop,
                   COALESCE(a.appropriate, 0)      AS appropriate,
                   COALESCE(a.final_budget_cop, 0) - COALESCE(a.appropriate, 0) AS disponible,
                   {cols}
            FROM acquisitions a
            LEFT JOIN pids       p   ON p.id   = a.pid_id
            LEFT JOIN activities act ON act.id = a.activity_id
            LEFT JOIN rubros     ru  ON ru.id  = a.rubro_id
            ORDER BY a.process_number, a.id
        """)).mappings().all()]
    except Exception as e:
        logging.error(f"Failed to list available acquisitions: {str(e)}")
        raise PruebaNotFoundError(str(e))


def lineas_por_ids(ids: list[int], db: Session) -> dict[int, dict]:

    if not ids:
        return {}
    try:
        cols = ", ".join(EDITABLE_FIELDS)
        rows = (
            db.execute(
                text(f"""
            SELECT id, COALESCE(final_budget_cop, 0) - COALESCE(appropriate, 0) AS disponible, {cols}
            FROM acquisitions WHERE id = ANY(:ids)
        """),
                {"ids": ids},
            )
            .mappings()
            .all()
        )
        return {r["id"]: dict(r) for r in rows}
    except Exception as e:
        logging.error(f"Failed to get acquisitions by ids: {str(e)}")
        raise PruebaNotFoundError(str(e))


def lineas_creadas(pad_approval_id: int, db: Session) -> list[dict]:

    try:
        return [
            dict(r)
            for r in db.execute(
                text("""
            SELECT a.id AS acquisition_id, a.process_number, a.detail,
                   p.pad AS pad_name, COALESCE(a.final_budget_cop, 0) AS final_budget_cop,
                   a.rubro_id, ru.rubros AS rubro_largo
            FROM pad_modification_lines l
            JOIN acquisitions a ON a.id = l.created_acquisition_id
            LEFT JOIN pids   p  ON p.id = a.pid_id
            LEFT JOIN rubros ru ON ru.id = a.rubro_id
            WHERE l.pad_approval_id = :id AND l.operation = 'CREATE'
            ORDER BY a.process_number
        """),
                {"id": pad_approval_id},
            )
            .mappings()
            .all()
        ]
    except Exception as e:
        logging.error(f"Failed to list created acquisitions: {str(e)}")
        raise PruebaNotFoundError(str(e))


def asignar_rubro(acquisition_id: int, rubro_id: int, code: str, db: Session) -> None:
    try:
        db.execute(
            text("""
            UPDATE acquisitions SET rubro_id = :r, version_update = :c, updated_at = now()
            WHERE id = :a
        """),
            {"r": rubro_id, "c": code, "a": acquisition_id},
        )
    except Exception as e:
        logging.error(f"Failed to assign rubro: {str(e)}")
        raise PruebaCreationError(str(e))
