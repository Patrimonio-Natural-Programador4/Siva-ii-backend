# REPOSITORY MODIFICACIÓN PAD (tabla pad_approval)

import logging
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import text
from dto.PadApprovalDTO import PadApprovalListDTO
from entity.pad_approval import PadApproval
from exceptions import PruebaCreationError, PruebaNotFoundError

CONSECUTIVO_INICIAL: dict[int, int] = {2026: 0}

ESTADOS_ABIERTOS = [1, 2, 3]  # Creado, Revisión, Solicitud de ajustes


CATALOGOS = {
    "pid_id": ("pids", "pad"),
    "activity_id": ("activities", "code"),
    "expense_category_id": ("expense_categories", "name"),
    "purchase_type_id": ("purchase_types", "name"),
    "general_cat_id": ("general_categories", "name"),
    "person_id_implementer": ("implementers", "acronym"),
    "person_id_executer": ("implementers", "acronym"),
    "kfw_id": ("kfw_observations", "id"),
    "rubro_id": ("rubros", "rubros"),
}


def listar_pad_approval_sp(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    estado: int | None = None,
    filtro: str | None = None,
    programa: int | None = None,
) -> list[PadApprovalListDTO]:
    try:
        query = text("""
            SELECT * FROM list_pad_approval(
                CAST(:filtro AS TEXT), CAST(:v_status AS BIGINT),
                CAST(:v_program AS BIGINT), :page, :page_size
            )
        """)

        result = db.execute(
            query,
            {
                "filtro": filtro,
                "v_status": estado,
                "v_program": programa,
                "page": page,
                "page_size": page_size,
            },
        ).fetchall()

        return [
            PadApprovalListDTO(
                id=row.id,
                guid=row.guid,
                code=row.code,
                operaciones=row.operaciones,
                justification=row.justification,
                state_id=row.state_id,
                state=row.state,
                program_id=row.program_id,
                program_name=row.program_name,
                approval_request_id=row.approval_request_id,
                approval_status_id=row.approval_status_id,
                current_step=row.current_step,
                total_lineas_nuevas=row.total_lineas_nuevas,
                total_lineas_editadas=row.total_lineas_editadas,
                total_movimientos=row.total_movimientos,
                lineas_sin_rubro=row.lineas_sin_rubro,
                applied_at=row.applied_at,
                created_at=row.created_at,
                total_count=row.total_count,
            )
            for row in result
        ]
    except Exception as e:
        logging.error(f"Failed to fetch pad approvals: {str(e)}")
        raise PruebaNotFoundError(str(e))


def crear_pad_approval(approval: PadApproval, db: Session) -> PadApproval:

    try:
        db.add(approval)
        db.flush()
        return approval
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to create PadApproval: {str(e)}")
        raise PruebaCreationError(str(e))


def obtener_por_id(id: int, db: Session) -> PadApproval | None:
    try:
        return db.query(PadApproval).filter(PadApproval.id == id).first()
    except Exception as e:
        logging.error(f"Failed to get PadApproval by id: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_por_guid(guid: str, db: Session) -> PadApproval | None:
    try:
        return db.query(PadApproval).filter(PadApproval.guid == guid).first()
    except Exception as e:
        logging.error(f"Failed to get PadApproval by guid: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_por_guid_id_solicitud_aprobacion(
    guid: str, id_solicitud_aprobacion: int, db: Session
) -> PadApproval | None:
    try:
        return (
            db.query(PadApproval)
            .filter(
                PadApproval.guid == guid,
                PadApproval.approval_request_id == id_solicitud_aprobacion,
            )
            .first()
        )
    except Exception as e:
        logging.error(
            f"Failed to get PadApproval by guid and approval_request_id: {str(e)}"
        )
        raise PruebaNotFoundError(str(e))


def siguiente_consecutivo(db: Session) -> str:

    try:
        year = date.today().year
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext('pad_approval.code'))"))
        ultimo = db.execute(
            text("""
            SELECT COALESCE(MAX(split_part(code, '-', 4)::int), 0)
            FROM pad_approval
            WHERE code LIKE 'VA-II-MOD-%-' || :y
        """),
            {"y": str(year)},
        ).scalar_one()
        numero = max(ultimo, CONSECUTIVO_INICIAL.get(year, 0)) + 1
        return f"VA-II-MOD-{numero:03d}-{year}"
    except Exception as e:
        logging.error(f"Error al generar el consecutivo de pad_approval: {str(e)}")
        raise Exception(
            f"Error de base de datos al generar el consecutivo: {str(e)}"
        ) from e


def lineas_en_otras_solicitudes_abiertas(
    pad_approval_id: int | None, ids: list[int], db: Session
) -> list[int]:

    if not ids:
        return []
    try:
        return list(
            db.execute(
                text("""
            SELECT DISTINCT x.line_id FROM (
                SELECT l.acquisition_id AS line_id, l.pad_approval_id
                  FROM pad_modification_lines l WHERE l.operation = 'EDIT'
                UNION ALL SELECT m.origin_line, m.pad_approval_id FROM pad_modification_movements m
                UNION ALL SELECT m.destination_line, m.pad_approval_id FROM pad_modification_movements m
            ) x
            JOIN pad_approval pa ON pa.id = x.pad_approval_id
            WHERE pa.pad_approval_states_id = ANY(:abiertos)
              AND (CAST(:aid AS BIGINT) IS NULL OR pa.id <> :aid)
              AND x.line_id = ANY(:ids)
        """),
                {"abiertos": ESTADOS_ABIERTOS, "aid": pad_approval_id, "ids": ids},
            )
            .scalars()
            .all()
        )
    except Exception as e:
        logging.error(f"Failed to check lines in open pad approvals: {str(e)}")
        raise PruebaNotFoundError(str(e))


def ids_inexistentes(tabla: str, ids: set[int], db: Session) -> set[int]:

    if not ids:
        return set()
    try:
        existentes = set(
            db.execute(
                text(f"SELECT id FROM {tabla} WHERE id = ANY(:ids)"), {"ids": list(ids)}
            )
            .scalars()
            .all()
        )
        return ids - existentes
    except Exception as e:
        logging.error(f"Failed to validate ids in {tabla}: {str(e)}")
        raise PruebaNotFoundError(str(e))


def catalogo(tabla: str, columna: str, db: Session) -> list[dict]:

    try:
        return [
            dict(r)
            for r in db.execute(
                text(
                    f"SELECT id, {columna}::text AS nombre FROM {tabla} ORDER BY {columna}"
                )
            )
            .mappings()
            .all()
        ]
    except Exception as e:
        logging.error(f"Failed to list catalog {tabla}: {str(e)}")
        raise PruebaNotFoundError(str(e))


def aplicar_modificacion(pad_approval_id: int, db: Session) -> None:

    db.execute(text("SELECT apply_pad_modification(:id)"), {"id": pad_approval_id})
