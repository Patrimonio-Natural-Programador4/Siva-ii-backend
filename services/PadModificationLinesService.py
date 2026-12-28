"""Reglas de pad_modification_lines: líneas a crear o editar, y el rubro final."""

from collections import defaultdict
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from dto.PadModificationsLinesDTO import (
    AsignarRubroItem,
    LineaCreadaOut,
    LineaEditadaIn,
    LineaNuevaIn,
    LineaPadOption,
)
from entity.pad_modification_lines import PadModificationLines
from repository import PadApprovalRepository, PadModificationLinesRepository
from repository.PadApprovalRepository import CATALOGOS
from repository.PadModificationLinesRepository import EDITABLE_FIELDS


def _json(d: dict) -> dict:

    return {k: (str(v) if isinstance(v, Decimal) else v) for k, v in d.items()}


OBLIGATORIOS_NUEVA = {
    "detail": "detalle",
    "pid_id": "PID",
    "activity_id": "actividad",
    "expense_category_id": "categoría de gasto",
    "purchase_type_id": "tipo de compra",
    "general_cat_id": "categoría general",
    "person_id_implementer": "implementadora",
    "person_id_executer": "ejecutora",
}


def validar_datos(nuevas: list[LineaNuevaIn], editadas: list[LineaEditadaIn]) -> None:

    for i, ln in enumerate(nuevas, start=1):
        nombre = ln.temp_key or f"línea nueva {i}"
        if not (ln.temp_key or "").strip():
            raise HTTPException(400, f"La línea nueva {i} no tiene temp_key.")
        if len(ln.temp_key) > 40:
            raise HTTPException(
                400, f"El temp_key '{ln.temp_key}' supera 40 caracteres."
            )
        if ln.data is None:
            raise HTTPException(400, f"La {nombre} no tiene datos.")
        d = ln.data
        for campo, etiqueta in OBLIGATORIOS_NUEVA.items():
            valor = getattr(d, campo)
            if valor is None or (isinstance(valor, str) and not valor.strip()):
                raise HTTPException(400, f"En {nombre} falta: {etiqueta}.")
        if d.rubro_id is not None:
            raise HTTPException(
                400, f"En {nombre} no se asigna rubro: se asigna al final del flujo."
            )
        if not (d.type or "").strip():
            raise HTTPException(400, f"En {nombre} falta el tipo.")
        if d.trm is not None and d.trm <= 0:
            raise HTTPException(400, f"En {nombre} la TRM debe ser mayor que 0.")
        for campo in ("initial_budget_cop", "initial_budget_usd", "initial_budget_eur"):
            if getattr(d, campo) is not None and getattr(d, campo) < 0:
                raise HTTPException(
                    400, f"En {nombre} el presupuesto no puede ser negativo."
                )
        if d.contracts_qty is not None and d.contracts_qty < 0:
            raise HTTPException(
                400, f"En {nombre} la cantidad de contratos no puede ser negativa."
            )

    for i, le in enumerate(editadas, start=1):
        if not le.acquisition_id:
            raise HTTPException(
                400, f"La línea editada {i} no indica qué línea se edita."
            )
        if le.data is None:
            raise HTTPException(
                400, f"La línea {le.acquisition_id} no tiene datos para editar."
            )
        if le.data.contracts_qty is not None and le.data.contracts_qty < 0:
            raise HTTPException(
                400,
                f"En la línea {le.acquisition_id} la cantidad de contratos no puede ser negativa.",
            )


def listar_disponibles(db: Session) -> list[LineaPadOption]:

    return [
        LineaPadOption(
            id=r["id"],
            process_number=r["process_number"],
            code=r["code"],
            pad_name=r["pad_name"],
            activity_code=r["activity_code"],
            rubro_largo=r["rubro_largo"],
            rubro_corto=r["rubro_corto"],
            detail=r["detail"],
            final_budget_cop=r["final_budget_cop"],
            appropriate=r["appropriate"],
            disponible=r["disponible"],
            data={k: r[k] for k in EDITABLE_FIELDS},
        )
        for r in PadModificationLinesRepository.lineas_disponibles(db)
    ]


def validar_catalogos(
    nuevas: list[LineaNuevaIn], editadas: list[LineaEditadaIn], db: Session
) -> None:

    por_tabla: dict[str, set[int]] = defaultdict(set)
    datos = [l.data.model_dump(exclude_none=True) for l in nuevas]
    datos += [l.data.model_dump(exclude_none=True) for l in editadas]
    for d in datos:
        for campo, (tabla, _) in CATALOGOS.items():
            if campo in d:
                por_tabla[tabla].add(d[campo])
    for tabla, valores in por_tabla.items():
        faltan = PadApprovalRepository.ids_inexistentes(tabla, valores, db)
        if faltan:
            raise HTTPException(
                400, f"Valores inexistentes en {tabla}: {sorted(faltan)}"
            )


def guardar(
    pad_approval_id: int,
    nuevas: list[LineaNuevaIn],
    editadas: list[LineaEditadaIn],
    db: Session,
) -> dict[str, int]:
    """borrador de las líneas"""
    key_to_id: dict[str, int] = {}

    # Líneas nuevas: todo va en data_after (sin rubro)
    for ln in nuevas:
        linea = PadModificationLinesRepository.agregar(
            PadModificationLines(
                pad_approval_id=pad_approval_id,
                operation="CREATE",
                temp_key=ln.temp_key,
                data_after=_json(ln.data.model_dump(mode="json", exclude={"rubro_id"})),
                observation=ln.observation,
            ),
            db,
        )
        key_to_id[ln.temp_key] = linea.id

    # Ediciones: solo lo que cambia; antes → data_before, después → data_after
    actuales = PadModificationLinesRepository.lineas_por_ids(
        [l.acquisition_id for l in editadas], db
    )
    for le in editadas:
        pedidos = le.data.model_dump(mode="json", exclude_unset=True)
        antes = {k: actuales[le.acquisition_id][k] for k in pedidos}
        cambios = {k: v for k, v in pedidos.items() if v != antes.get(k)}
        if not cambios:
            raise HTTPException(400, f"La línea {le.acquisition_id} no tiene cambios.")
        PadModificationLinesRepository.agregar(
            PadModificationLines(
                pad_approval_id=pad_approval_id,
                operation="EDIT",
                acquisition_id=le.acquisition_id,
                data_before=_json({k: antes[k] for k in cambios}),
                data_after=_json(cambios),
                observation=le.observation,
            ),
            db,
        )

    return key_to_id


def lineas_creadas(pad_approval_id: int, db: Session) -> list[LineaCreadaOut]:
    return [
        LineaCreadaOut(**r)
        for r in PadModificationLinesRepository.lineas_creadas(pad_approval_id, db)
    ]


def asignar_rubros(
    pad_approval_id: int, code: str, items: list[AsignarRubroItem], db: Session
) -> None:

    if not items:
        raise HTTPException(400, "Debe enviar al menos una línea con su rubro.")
    if any(not i.acquisition_id or not i.rubro_id for i in items):
        raise HTTPException(400, "Cada línea debe tener acquisition_id y rubro_id.")
    creadas = {
        r["acquisition_id"]
        for r in PadModificationLinesRepository.lineas_creadas(pad_approval_id, db)
    }
    ajenas = [i.acquisition_id for i in items if i.acquisition_id not in creadas]
    if ajenas:
        raise HTTPException(
            400, f"Estas líneas no fueron creadas por esta solicitud: {ajenas}"
        )
    faltan = PadApprovalRepository.ids_inexistentes(
        "rubros", {i.rubro_id for i in items}, db
    )
    if faltan:
        raise HTTPException(400, f"Rubros inexistentes: {sorted(faltan)}")
    for i in items:
        PadModificationLinesRepository.asignar_rubro(
            i.acquisition_id, i.rubro_id, code, db
        )
