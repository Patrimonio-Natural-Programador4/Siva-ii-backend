from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from dto.AccionesSolicitudAprobacionDTO import AccionSolicitudAprobacion
from dto.PadApprovalDTO import (
    CatalogosOut,
    Opcion,
    PadApprovalBase,
    PadApprovalCreate,
    PadApprovalListDTO,
)
from dto.PadModificationsLinesDTO import AsignarRubroItem, LineaCreadaOut, LineaOut
from dto.ResponseRequest import ResponseRequest
from entity.pad_approval import PadApproval
from repository import (
    PadApprovalRepository,
    PadModificationLinesRepository,
    PadModificationsMovementsRepository,
    UsuariosRepository,
)
from services import (
    PadModificationLinesService,
    PadModificationsMovementsService,
    SolicitudesAprobacionService,
)

CATEGORIA_APROBACION_PAD = "APP_MPAD"  # approval category

# Estados (pad_approval_states) — los mismos de Estudios Previos
CREADO, REVISION, AJUSTES, ANULADO, APROBADO = 1, 2, 3, 4, 5
EDITABLES = (CREADO, AJUSTES)


def listar(
    search: str | None,
    state_id: int | None,
    program_id: int | None,
    page: int,
    page_size: int,
    db: Session,
) -> list[PadApprovalListDTO]:

    return PadApprovalRepository.listar_pad_approval_sp(
        db,
        page=page,
        page_size=page_size,
        estado=state_id,
        filtro=search,
        programa=program_id,
    )


def obtener_por_guid(guid: UUID, db: Session) -> PadApprovalBase:
    return _a_salida(_obtener_o_404(guid, db))


def catalogos(db: Session) -> CatalogosOut:
    def c(tabla: str, columna: str) -> list[Opcion]:
        return [Opcion(**x) for x in PadApprovalRepository.catalogo(tabla, columna, db)]

    return CatalogosOut(
        programas=c("programs", "name"),
        estados_pad=c("padstatus", "name"),
        pids=c("pids", "pad"),
        actividades=c("activities", "code"),
        categorias_gasto=c("expense_categories", "name"),
        tipos_compra=c("purchase_types", "name"),
        categorias_generales=c("general_categories", "name"),
        implementadoras=c("implementers", "acronym"),
        rubros=c("rubros", "rubros"),
    )


def crear(
    payload: PadApprovalCreate, usuario_guid: str, db: Session
) -> PadApprovalBase:
    payload = _validar_datos(payload)
    _validar_contra_bd(payload, None, db)
    approval = PadApproval(
        code=PadApprovalRepository.siguiente_consecutivo(db),  # consecutivo al CREAR
        pad_approval_states_id=CREADO,
        user_session=_usuario_id(usuario_guid, db),
    )
    _copiar_encabezado(approval, payload)
    PadApprovalRepository.crear_pad_approval(approval, db)
    _guardar_detalle(approval, payload, db)
    db.commit()
    db.refresh(approval)
    return _a_salida(approval)


def actualizar(guid: UUID, payload: PadApprovalCreate, db: Session) -> PadApprovalBase:
    approval = _obtener_o_404(guid, db)
    _exigir_estado(
        approval, EDITABLES, "Solo se edita en Creado o Solicitud de ajustes."
    )
    payload = _validar_datos(payload)
    _validar_contra_bd(payload, approval.id, db)
    _copiar_encabezado(approval, payload)
    # Se borra el detalle y se vuelve a guardar. Primero traslados (apuntan a líneas).
    PadModificationsMovementsRepository.eliminar_por_solicitud(approval.id, db)
    PadModificationLinesRepository.eliminar_por_solicitud(approval.id, db)
    db.flush()
    db.expire(approval, ["lines", "movements"])
    _guardar_detalle(approval, payload, db)
    db.commit()
    db.refresh(approval)
    return _a_salida(approval)


def anular(guid: UUID, db: Session) -> PadApprovalBase:
    approval = _obtener_o_404(guid, db)
    _exigir_estado(
        approval, EDITABLES, "Solo se anula en Creado o Solicitud de ajustes."
    )
    approval.pad_approval_states_id = ANULADO  # no se borra: conserva el consecutivo
    db.commit()
    db.refresh(approval)
    return _a_salida(approval)


# Flujo de aprobación
def enviar(guid: UUID, usuario_guid: str, db: Session) -> PadApprovalBase:
    """Envía a aprobación. Si viene de 'Solicitud de ajustes' se crea una solicitud
    nueva en approval_requests, como hace Estudios Previos."""
    approval = _obtener_o_404(guid, db)
    _exigir_estado(approval, EDITABLES, "La solicitud ya está en el flujo.")
    if not (approval.lines or approval.movements):
        raise HTTPException(400, "La solicitud no tiene cambios.")

    approval.approval_request_id = (
        SolicitudesAprobacionService.crear_solicitud_aprobacion(
            _id_categoria(db),
            approval.id,  # related_record_id
            _usuario_id(usuario_guid, db),
            approval.code,  # VA-II-MOD-NNN-AAAA
            db,
            None,  # id_supervisor
            id_programa=approval.program_id,
        )
    )
    if not approval.approval_request_id:
        raise HTTPException(
            400, "No se encontró un flujo de aprobación para este programa y usuario."
        )

    approval.pad_approval_states_id = REVISION
    db.commit()
    db.refresh(approval)
    return _a_salida(approval)


def validar_acciones(guid: UUID, usuario_guid: str, db: Session) -> ResponseRequest:
    """¿El usuario actual puede aprobar o pedir ajustes en el paso actual?"""
    approval = _obtener_o_404(guid, db)
    return SolicitudesAprobacionService.validar_habilitar_acciones_solicitud_aprobacion(
        approval.id, _id_categoria(db), usuario_guid, db
    )


def procesar_accion(
    guid: UUID, accion: AccionSolicitudAprobacion, usuario_guid: str, db: Session
) -> ResponseRequest:
    """Aprobar o solicitar ajustes. En el último paso aplica los cambios al PAD."""
    approval = _obtener_o_404(guid, db)
    _exigir_estado(approval, (REVISION,), "La solicitud no está en revisión.")

    accion.id_solicitud_aprobacion = approval.approval_request_id
    respuesta = SolicitudesAprobacionService.actualizar_ruta(
        accion,
        _id_categoria(db),
        _usuario_id(usuario_guid, db),
        db,
        id_supervisor=None,
        identity=approval.id,
    )
    if not respuesta.solicitud_exitosa:
        return respuesta

    try:
        if respuesta.mensaje == "RUTA_COMPLETA":
            # Primero Aprobado y después se aplica al PAD, en la misma transacción:
            # apply_pad_modification solo acepta solicitudes Aprobadas.
            approval.pad_approval_states_id = APROBADO
            db.flush()
            PadApprovalRepository.aplicar_modificacion(approval.id, db)
        elif respuesta.mensaje == "AJUSTES":
            approval.pad_approval_states_id = AJUSTES
        # "EN_PROCESO": sigue en Revisión (2)
        db.commit()
    except Exception as e:
        db.rollback()
        return ResponseRequest(
            solicitud_exitosa=False,
            mensaje=f"Aprobado en el flujo, pero no se pudo aplicar al PAD: {e}",
        )
    return respuesta


# Rubro
def lineas_creadas(guid: UUID, db: Session) -> list[LineaCreadaOut]:
    approval = _obtener_o_404(guid, db)
    return PadModificationLinesService.lineas_creadas(approval.id, db)


def asignar_rubros(
    guid: UUID, items: list[AsignarRubroItem], db: Session
) -> PadApprovalBase:
    approval = _obtener_o_404(guid, db)
    _exigir_estado(approval, (APROBADO,), "La solicitud aún no está aprobada.")
    PadModificationLinesService.asignar_rubros(approval.id, approval.code, items, db)
    db.commit()
    db.refresh(approval)
    return _a_salida(approval)


def _obtener_o_404(guid: UUID, db: Session) -> PadApproval:
    approval = PadApprovalRepository.obtener_por_guid(str(guid), db)
    if not approval:
        raise HTTPException(404, "Solicitud no encontrada.")
    return approval


def _exigir_estado(approval: PadApproval, estados: tuple, mensaje: str) -> None:
    if approval.pad_approval_states_id not in estados:
        raise HTTPException(409, mensaje)


def _usuario_id(usuario_guid: str, db: Session) -> int:
    usuario = UsuariosRepository.obtener_por_guid_msft(usuario_guid.strip(), db)
    if not usuario:
        raise HTTPException(404, "Usuario no encontrado")
    return usuario.id


def _id_categoria(db: Session) -> int:
    id_categoria = SolicitudesAprobacionService.obtener_categoria_aprobacion(
        CATEGORIA_APROBACION_PAD, db
    )
    if not id_categoria:
        raise HTTPException(
            400, f"No existe la categoría de aprobación {CATEGORIA_APROBACION_PAD}"
        )
    return id_categoria


def _validar_datos(payload: PadApprovalCreate) -> PadApprovalCreate:
    """Reglas del formulario (en Estudios Previos también se validan en el servicio).
    Devuelve el payload con las listas vacías en lugar de None."""
    payload = payload.model_copy(
        update={
            "has_create_line": bool(payload.has_create_line),
            "has_edit_line": bool(payload.has_edit_line),
            "has_movements": bool(payload.has_movements),
            "lineas_nuevas": payload.lineas_nuevas or [],
            "lineas_editadas": payload.lineas_editadas or [],
            "movimientos": payload.movimientos or [],
        }
    )
    if not payload.program_id:
        raise HTTPException(400, "El programa es obligatorio.")
    if not payload.pad_status_id:
        raise HTTPException(400, "El estado PAD es obligatorio.")
    if not (payload.justification or "").strip():
        raise HTTPException(400, "La justificación es obligatoria.")
    if not (payload.has_create_line or payload.has_edit_line or payload.has_movements):
        raise HTTPException(400, "Debe seleccionar al menos una acción.")

    PadModificationLinesService.validar_datos(
        payload.lineas_nuevas, payload.lineas_editadas
    )
    PadModificationMovementsService.validar_datos(payload.movimientos)

    for marcado, items, nombre in (
        (payload.has_create_line, payload.lineas_nuevas, "crear línea"),
        (payload.has_edit_line, payload.lineas_editadas, "editar línea"),
        (payload.has_movements, payload.movimientos, "movimientos"),
    ):
        if not marcado and items:
            raise HTTPException(
                400, f"Hay datos de '{nombre}' pero la acción no está marcada."
            )

    keys = [l.temp_key for l in payload.lineas_nuevas]
    if len(keys) != len(set(keys)):
        raise HTTPException(400, "temp_key repetido en líneas nuevas.")
    ids = [l.acquisition_id for l in payload.lineas_editadas]
    if len(ids) != len(set(ids)):
        raise HTTPException(
            400, "Una línea no puede editarse dos veces en la misma solicitud."
        )
    for m in payload.movimientos:
        if m.destination_temp_key and m.destination_temp_key not in keys:
            raise HTTPException(
                400, f"El destino '{m.destination_temp_key}' no es una línea nueva."
            )
    return payload


def _copiar_encabezado(approval: PadApproval, payload: PadApprovalCreate) -> None:
    approval.program_id = payload.program_id
    approval.pad_status_id = payload.pad_status_id
    approval.justification = payload.justification
    approval.has_create_line = payload.has_create_line
    approval.has_edit_line = payload.has_edit_line
    approval.has_movements = payload.has_movements


def _validar_contra_bd(
    payload: PadApprovalCreate, pad_approval_id: int | None, db: Session
) -> None:
    """Lo que Pydantic no puede validar porque necesita consultar la base."""
    # 1. Las líneas que se editan o mueven existen
    ids = {l.acquisition_id for l in payload.lineas_editadas}
    ids |= {m.origin_line for m in payload.movimientos}
    ids |= {m.destination_line for m in payload.movimientos if m.destination_line}
    lineas = PadModificationLinesRepository.lineas_por_ids(list(ids), db)
    if ids - lineas.keys():
        raise HTTPException(400, f"Líneas inexistentes: {sorted(ids - lineas.keys())}")

    ocupadas = PadApprovalRepository.lineas_en_otras_solicitudes_abiertas(
        pad_approval_id, list(ids), db
    )
    if ocupadas:
        raise HTTPException(
            409, f"Líneas ya incluidas en otra solicitud abierta: {sorted(ocupadas)}"
        )

    PadModificationMovementsService.validar_saldo(payload.movimientos, lineas)

    for tabla, valor in (
        ("programs", payload.program_id),
        ("padstatus", payload.pad_status_id),
    ):
        if PadApprovalRepository.ids_inexistentes(tabla, {valor}, db):
            raise HTTPException(400, f"Valores inexistentes en {tabla}: [{valor}]")
    PadModificationLinesService.validar_catalogos(
        payload.lineas_nuevas, payload.lineas_editadas, db
    )


def _guardar_detalle(
    approval: PadApproval, payload: PadApprovalCreate, db: Session
) -> None:
    key_to_id = PadModificationLinesService.guardar(
        approval.id, payload.lineas_nuevas, payload.lineas_editadas, db
    )
    PadModificationMovementsService.guardar(
        approval.id, payload.movimientos, key_to_id, db
    )
    db.flush()


def _a_salida(a: PadApproval) -> PadApprovalBase:
    return PadApprovalBase(
        id=a.id,
        guid=a.guid,
        code=a.code,
        program_id=a.program_id,
        program_name=a.program.name if a.program else None,
        pad_status_id=a.pad_status_id,
        has_create_line=a.has_create_line,
        has_edit_line=a.has_edit_line,
        has_movements=a.has_movements,
        justification=a.justification,
        state_id=a.pad_approval_states_id,
        state=a.state.state if a.state else "",
        approval_request_id=a.approval_request_id,
        applied_at=a.applied_at,
        user_session=a.user_session,
        created_at=a.created_at,
        lineas=[LineaOut.model_validate(l) for l in a.lines],
        movimientos=PadModificationMovementsService.a_salida(a),
        editable=a.pad_approval_states_id in EDITABLES,
    )
