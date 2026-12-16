from datetime import date, datetime, datetime
import json

from dto.AccionesSolicitudAprobacionDTO import (
    AccionSolicitudAprobacion,
    AccionSolicitudAprobacion,
)
from dto.ResponseRequest import ResponseRequest
from entity.approval_flow_steps import ApprovalFlowStep
from entity.users import Users
from entity.approval_request_history import ApprovalRequestHistory
from entity.approval_requests import ApprovalRequests
from entity.travel_requests import TravelRequests
from repository import (
    ApprovalCategoryRepository,
    ApprovalFlowRepository,
    ApprovalRequestHistoryRepository,
    ApprovalRequestsRepository,
    SolicitudesAprobacionRepository,
    UsuariosRepository,
)
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc, func
import logging
from dto.SolicitudAprobacionHistorialDTO import SolicitudAprobacionHistorialDTOBase
from entity.vw_approval_request_history import VWApprovalRequestHistory
from services import FlujosAprobacionService
from dto.previousStudies_flowsDTO import PreviousStudiesFlowItem

ESTADO_APROBACION_ENVIADO = 2
ESTADO_APROBACION_AJUSTES = 3
ESTADO_APROBACION_NO_APROBADO = 4
ESTADO_APROBACION_APROBADO = 5
ESTADO_APROBACION_PENDIENTE = 6
ESTADO_APROBACION_FINALIZADO = 7
ESTADO_APROBACION_AJUSTES_REALIZADOS = 8

ALIAS_CATEGORIA_APROBACION = {
    "SV": "SOL_VIA_ANT",
}


def obtener_categoria_aprobacion(tipo_solicitud: str, db: Session) -> int:
    tipo_normalizado = ALIAS_CATEGORIA_APROBACION.get(tipo_solicitud, tipo_solicitud)
    category = ApprovalCategoryRepository.obtener_por_codigo(tipo_normalizado, db)
    if not category:
        raise Exception(
            f"Categoría de aprobación no encontrada para el tipo {tipo_solicitud}"
        )
    return category.category_id


def obtener_solicitud_aprobacion_por_id_asociado_id_categoria(
    id_registro_asociado: int, id_categoria: int, db: Session
) -> list[SolicitudAprobacionHistorialDTOBase]:
    try:
        solicitudHistorial = ApprovalRequestHistoryRepository.obtener_historial_por_registro_asociado_categoria(
            id_registro_asociado, id_categoria, db
        )
        if len(solicitudHistorial) == 0:
            print(
                f"No se encontraron solicitudes de aprobación para el ID {id_registro_asociado} y categoría {id_categoria}."
            )
            return []

        # Convertir a DTO
        solicitudHistorialDTO = []
        for solicitud in solicitudHistorial:
            dto = SolicitudAprobacionHistorialDTOBase(
                id_historial=solicitud.history_id,
                id_solicitud_aprobacion=solicitud.approval_request_id,
                id_registro_asociado=solicitud.related_record_id,
                id_flujo_aprobacion=solicitud.approval_workflow_id,
                id_categoria=solicitud.category_id,
                id_estado_aprobacion_solicitud=solicitud.approval_status_id,
                id_rol_aprobacion=solicitud.approval_role_id,
                id_usuario=solicitud.user_id,
                id_estado_aprobacion_ruta=solicitud.approval_status_step_id,
                fecha_aprobacion=(
                    solicitud.approved_at if solicitud.approved_at else None
                ),
                fecha_crea=solicitud.created_at if solicitud.created_at else None,
                observaciones=solicitud.comments,
                id_ruta=solicitud.step_id,
                orden=solicitud.step_order,
                # asigna_presupuesto_viajes=solicitud.asigna_presupuesto_viajes,
                # ajusta_itinerario_viajes=solicitud.ajusta_itinerario_viajes,
                rol=solicitud.rol,
                usuario=solicitud.user,
                categoria_aprobacion=solicitud.approval_category,
                guid=solicitud.guid,
                estado_aprobacion_ruta=solicitud.approval_route_status,
            )
            solicitudHistorialDTO.append(dto)

        return solicitudHistorialDTO
    except Exception as e:
        logging.error(f"Error al obtener solicitud de aprobación: {e}")
        raise


# mine
def obtener_flujo_estudios_previos(db: Session) -> list[PreviousStudiesFlowItem]:
    rows = ApprovalRequestHistoryRepository.listar_flujo_estudios_previos(db)
    return [PreviousStudiesFlowItem.model_validate(r) for r in rows]


################################################################


def crear_solicitud_aprobacion(
    id_categoria_aprobacion: int,
    id_registro_asociado: int,
    id_usuario_solicita: int,
    codigo_instrumento: str,
    db: Session,
    id_supervisor: int = None,
    id_programa: int = None,
    regla: str = None,
    id_revisor: int = None,
    id_paso_revisor: int = None,
) -> int:
    try:

        numSolicitudes = SolicitudesAprobacionRepository.numero_solicitudes(db)
        fecha_actual = date.today()
        (
            id_flujo_aprobacion,
            categoria,
            id_rol_aprobacion,
            id_ruta,
            label_aprobacion,
            label_ajuste,
            label_pendiente,
        ) = FlujosAprobacionService.obtener_flujo_aprobacion_x_categoria_x_usuario_inicio_flujo(
            id_categoria_aprobacion, id_usuario_solicita, db, id_programa, regla
        )

        if not id_flujo_aprobacion:
            print(
                f"No se encontró un flujo de aprobación para la categoría {id_categoria_aprobacion} y usuario {id_usuario_solicita}"
            )
            print("No se encontró un flujo de aprobación válido.")

        if id_revisor is not None:
            paso_inicial = db.query(ApprovalFlowStep).filter(
                ApprovalFlowStep.step_id == id_ruta
            ).first()
            siguiente_rol, siguiente_paso, _, _, _, _ = (
                FlujosAprobacionService.obtener_siguiente_paso_ruta(
                    id_categoria_aprobacion, 1, id_flujo_aprobacion, db
                )
            )
            if (
                not paso_inicial or not paso_inicial.assign_reviewer
                or siguiente_paso != id_paso_revisor
                or not ApprovalRequestHistoryRepository.usuario_asignable_rol(
                    siguiente_rol, id_revisor, db
                )
            ):
                raise ValueError("El revisor seleccionado ya no está disponible para este flujo")

        nueva_solicitud = ApprovalRequests(
            approval_workflow_id=id_flujo_aprobacion,
            approval_status_id=ESTADO_APROBACION_PENDIENTE,
            requester_user_id=id_usuario_solicita,
            name=f"Requerimiento de aprobación de {categoria}",
            code=f"SIVA-RA-{fecha_actual.year}-{numSolicitudes + 1}",
            created_date=datetime.now(),
            current_step=2,
            related_record_id=id_registro_asociado,
            instrument_code=codigo_instrumento,
        )

        db.add(nueva_solicitud)
        db.commit()
        db.refresh(nueva_solicitud)
        print(
            f"Asignando inicio de ruta para la solicitud {nueva_solicitud.approval_request_id}"
        )
        asignar_inicio_ruta(
            nueva_solicitud.approval_request_id,
            id_rol_aprobacion,
            id_usuario_solicita,
            id_ruta,
            db,
            label_aprobacion,
        )

        flujo_aprobacion = ApprovalFlowRepository.obtener_flujo(id_flujo_aprobacion, db)
        if flujo_aprobacion and flujo_aprobacion.is_parallel_approval:
            siguientes_pasos = FlujosAprobacionService.obtener_siguientes_pasos_ruta(
                id_categoria_aprobacion, 1, id_flujo_aprobacion, db
            )
            for (
                id_rol_aprobacion,
                id_ruta,
                es_supervisor,
                _,
                _,
                label_pendiente,
            ) in siguientes_pasos:
                asignar_siguiente_paso(
                    nueva_solicitud.approval_request_id,
                    id_rol_aprobacion,
                    id_ruta,
                    db,
                    (
                        id_revisor if id_ruta == id_paso_revisor and id_revisor is not None
                        else id_supervisor if es_supervisor or id_supervisor is not None
                        else None
                    ),
                    label_pendiente,
                    propagar_error=id_revisor is not None and id_ruta == id_paso_revisor,
                )
        else:
            id_rol_aprobacion, id_ruta, es_supervisor, _, _, label_pendiente = (
                FlujosAprobacionService.obtener_siguiente_paso_ruta(
                    id_categoria_aprobacion, 1, id_flujo_aprobacion, db
                )
            )
            asignar_siguiente_paso(
                nueva_solicitud.approval_request_id,
                id_rol_aprobacion,
                id_ruta,
                db,
                id_revisor if id_ruta == id_paso_revisor and id_revisor is not None
                else id_supervisor if es_supervisor else None,
                label_pendiente,
                propagar_error=id_revisor is not None and id_ruta == id_paso_revisor,
            )

        return nueva_solicitud.approval_request_id
    except Exception as e:
        logging.error(f"Error al crear solicitud de aprobación: {e}")
        db.rollback()
        raise


def asignar_inicio_ruta(
    id_solicitud: int,
    id_rol_aprobacion: int,
    id_usuario: int,
    id_ruta: int,
    db: Session,
    label_aprobacion: str = None,
) -> None:
    try:
        print(f"Asignando inicio de ruta para la solicitud {id_solicitud}")
        solicitud_historial = ApprovalRequestHistory(
            approval_request_id=id_solicitud,
            approval_role_id=id_rol_aprobacion,
            user_id=id_usuario,
            approval_status_id=ESTADO_APROBACION_ENVIADO,
            approved_at=datetime.now(),
            created_at=datetime.now(),
            received_at=datetime.now(),
            comments="Solicitud envíada para aprobación",
            step_id=id_ruta,
            state_label=label_aprobacion,
        )
        asignar_usuario_aprobo_si_aplica(solicitud_historial, db)
        db.add(solicitud_historial)
        db.commit()

        # Lógica para asignar la ruta de inicio
        # ...

    except Exception as e:
        logging.error(f"Error al asignar inicio de ruta: {e}")
        db.rollback()


def asignar_usuario_aprobo_si_aplica(
    historial: ApprovalRequestHistory, db: Session
) -> None:
    if historial.approval_status_id != ESTADO_APROBACION_PENDIENTE:
        historial.approved_by_user = obtener_usuario_aprobo(historial.user_id, db)


def obtener_usuario_aprobo(id_usuario: int, db: Session) -> str | None:
    if id_usuario is None:
        return None
    usuario = UsuariosRepository.obtener_usuario_por_id([id_usuario], db)
    usuario = usuario[0] if usuario else None
    if not usuario:
        return None
    return (
        (usuario.first_name or "")
        + " "
        + (usuario.other_name or "")
        + " "
        + (usuario.last_name or "")
        + " "
        + (usuario.other_last_name or "")
    ).strip()


def asignar_siguiente_paso(
    id_solicitud: int,
    id_rol_aprobacion: int,
    id_ruta: int,
    db: Session,
    id_supervisor: int = None,
    label_pendiente: str = None,
    origin_user_id: int = None,
    origin_approval_rol_id: int = None,
    propagar_error: bool = False,
) -> None:
    try:
        print(f"Asignando siguiente paso para la solicitud {id_solicitud}")
        solicitud_historial = ApprovalRequestHistory(
            approval_request_id=id_solicitud,
            approval_role_id=id_rol_aprobacion,
            approval_status_id=ESTADO_APROBACION_PENDIENTE,
            created_at=datetime.now(),
            received_at=datetime.now(),
            comments=None,
            step_id=id_ruta,
            user_id=id_supervisor,
            state_label=label_pendiente,
            origin_user_id=origin_user_id,
            origin_approval_rol_id=origin_approval_rol_id,
        )
        asignar_usuario_aprobo_si_aplica(solicitud_historial, db)
        db.add(solicitud_historial)
        db.commit()
    except Exception as e:
        logging.error(f"Error al asignar siguiente paso: {e}")
        db.rollback()
        if propagar_error:
            raise


def obtener_usuarios_disponibles_ajuste(
    solicitud: ApprovalRequests, db: Session
) -> list[dict]:
    if solicitud.current_step is None or solicitud.current_step <= 1:
        return []

    historial = ApprovalRequestHistoryRepository.obtener_usuarios_disponibles_ajuste(
        solicitud.approval_request_id, solicitud.current_step, db
    )

    usuarios: list[dict] = []
    vistos: set[tuple[int | None, int | None]] = set()
    for item in historial:
        llave = (item.approval_role_id, item.user_id)
        if llave in vistos:
            continue
        vistos.add(llave)
        usuarios.append(
            {
                "id_rol_aprobacion_ajuste": item.approval_role_id,
                "usuario": item.user,
                "id_usuario_ajuste": item.user_id,
            }
        )
    return usuarios


def validar_habilitar_acciones_solicitud_aprobacion(
    id_registro_asociado: int,
    id_categoria: int,
    user_oid: str,
    db: Session,
    guid_solicitante=None,
) -> ResponseRequest:
    solicitud = ApprovalRequestsRepository.obtener_solicitud_por_registro_categoria(
        id_registro_asociado, db
    )
    respuesta = ResponseRequest(solicitud_exitosa=True)
    if not solicitud:
        return ResponseRequest(solicitud_exitosa=False, mensaje="{}")

    usuario_actual = UsuariosRepository.obtener_por_guid_msft(user_oid, db)

    solicitudHistorial = (
        ApprovalRequestHistoryRepository.obtener_historial_ultima_aprobacion(
            id_registro_asociado, id_categoria, db
        )
    )
    if not solicitudHistorial:
        content = {
            "usuario_solicito": (
                True if str(guid_solicitante) == str(user_oid) else False
            ),
            "mensaje": "No se encontró una solicitud de aprobación para el ID y categoría proporcionados.",
        }
        respuesta = ResponseRequest(
            solicitud_exitosa=False, mensaje=json.dumps(content)
        )
        return respuesta

    flujo_aprobacion = ApprovalFlowRepository.obtener_flujo(
        solicitudHistorial.approval_workflow_id, db
    )
    if flujo_aprobacion and flujo_aprobacion.is_parallel_approval:
        historial_pendiente = None
        flujo_ruta = None
        for (
            pendiente
        ) in ApprovalRequestHistoryRepository.obtener_historiales_pendientes(
            solicitudHistorial.approval_request_id, db
        ):
            rutas_usuario = (
                FlujosAprobacionService.obtener_flujos_aprobacion_ruta_orden(
                    id_categoria,
                    usuario_actual.id,
                    pendiente.step_order,
                    solicitudHistorial.approval_workflow_id,
                    db,
                )
            )
            ruta_usuario = next(
                (ruta for ruta in rutas_usuario if ruta.step_id == pendiente.step_id),
                None,
            )
            if not ruta_usuario and pendiente.user_id == usuario_actual.id:
                ruta_usuario = ApprovalFlowRepository.obtener_paso(
                    pendiente.step_id, db, solo_activo=True
                )

            if (ruta_usuario and (
                pendiente.user_id != None and pendiente.user_id == usuario_actual.id
            )) or (ruta_usuario and (
                pendiente.user_id == usuario_actual.id
                or (pendiente.user_id == None)
                # or not getattr(ruta_usuario, "is_supervisor", False)
            )):
                historial_pendiente = pendiente
                flujo_ruta = ruta_usuario
                break

        if not historial_pendiente:
            content = {
                "mensaje": "No se encontró una asignación pendiente para el usuario.",
                "usuario_solicito": False,
            }
            return ResponseRequest(solicitud_exitosa=False, mensaje=json.dumps(content))

        usuarios_disponibles_ajustes = []
        validaciones = validar_aprobaciones_anteriores(
            historial_pendiente.approval_request_id,
            historial_pendiente.step_order,
            db,
        )
        for aprobacion in validaciones:
            if not any(
                usuario["id_rol_aprobacion_ajuste"] == aprobacion.approval_role_id
                for usuario in usuarios_disponibles_ajustes
            ):
                usuarios_disponibles_ajustes.append(
                    {
                        "id_rol_aprobacion_ajuste": aprobacion.approval_role_id,
                        "usuario": f"{aprobacion.rol} ({aprobacion.user})",
                        "id_usuario_ajuste": aprobacion.user_id,
                    }
                )

        usuario_solicito = (
            flujo_ruta.step_order == 1
            and str(user_oid).strip() == str(guid_solicitante).strip()
        )
        content = {
            "usuario_solicito": usuario_solicito,
            "orden_actual": historial_pendiente.step_order,
            "id_estado_aprobacion_ruta": historial_pendiente.approval_status_step_id,
            "usuarios_disponibles_ajustes": usuarios_disponibles_ajustes,
            "habilitar_solicitar_ajustes": bool(usuarios_disponibles_ajustes),
            "id_estado_solicitud": historial_pendiente.approval_status_id,
            "Asigna revisor": flujo_ruta.assign_reviewer if flujo_ruta else False,
            "roles_disponibles_asignar": (
                validar_usuarios_disponibles_asignar(historial_pendiente, db)
                if flujo_ruta.assign_reviewer
                else "[]"
            ),
        }
        return ResponseRequest(
            solicitud_exitosa=True,
            mensaje=json.dumps(content),
            identity=solicitud.approval_request_id,
        )

    flujoRuta = FlujosAprobacionService.obtener_flujo_aprobacion_ruta_orden(
        id_categoria,
        usuario_actual.id,
        solicitudHistorial.step_order,
        solicitudHistorial.approval_workflow_id,
        db,
    )

    # paso_actual = _obtener_paso_actual(solicitud, db)
    # historial_pendiente = _obtener_historial_pendiente(solicitud, paso_actual, db)
    # usuarios_disponibles_ajuste = obtener_usuarios_disponibles_ajuste(solicitud, db)
    # puede_actuar = _usuario_puede_actuar(usuario_actual, paso_actual, historial_pendiente, db)

    # acciones = {
    #     "id_solicitud_aprobacion": solicitud.approval_request_id,
    #     "asigna_presupuesto_viajes": paso_actual.assign_travel_budget if paso_actual else False,
    #     "ajusta_itinerario_viajes": paso_actual.adjust_travel_itinerary if paso_actual else False,
    #     "valida_soportes": paso_actual.validate_supporting_documents if paso_actual else False,
    #     "valida_soportes_hotel": paso_actual.validate_hotel_documents if paso_actual else False,
    #     "deshabilita_conceptos_anticipo": paso_actual.disable_advance_concepts if paso_actual else False,
    #     "agrega_rpc": paso_actual.add_rpc if paso_actual else False,
    #     "agrega_documento_contable": paso_actual.add_accounting_document if paso_actual else False,
    #     "agrega_tarjeta_asistencia_medica": paso_actual.add_medical_assistance_card if paso_actual else False,
    #     "agrega_comprobante_egreso": paso_actual.add_expense_voucher if paso_actual else False,
    #     "habilitar_pago": paso_actual.enable_payment if paso_actual else False,
    #     "orden_actual": solicitud.current_step,
    #     "id_estado_aprobacion_ruta": historial_pendiente.approval_status_id if historial_pendiente else None,
    #     "usuarios_disponibles_ajustes": usuarios_disponibles_ajuste,
    #     "usuario_solicito": str(guid_solicitante) == str(user_oid) if guid_solicitante else False,
    #     "habilitar_solicitar_ajustes": len(usuarios_disponibles_ajuste) > 0,
    #     "id_estado_solicitud": solicitud.approval_status_id,
    # }

    # return ResponseRequest(
    #     solicitud_exitosa=puede_actuar,
    #     mensaje=json.dumps(acciones),
    #     identity=solicitud.approval_request_id,
    # )

    if not flujoRuta or (
        flujoRuta.is_supervisor and ((solicitudHistorial.user_id != usuario_actual.id))
    ) or (solicitudHistorial.user_id != None and solicitudHistorial.user_id != usuario_actual.id):
        print(
            "No se encontró un flujo de aprobación válido o el usuario no tiene permisos."
        )
        respuesta.solicitud_exitosa = False
        content = {
            "mensaje": "No se encontró un flujo de aprobación pendiente para la solicitud y usuario proporcionados."
        }
        respuesta.mensaje = json.dumps(content)
        return respuesta
    else:
        if solicitudHistorial.approval_status_id == ESTADO_APROBACION_PENDIENTE or (
            solicitudHistorial.approval_status_id == ESTADO_APROBACION_AJUSTES
            and usuario_actual.id == solicitudHistorial.user_id
        ):
            usuarios_disponibles_ajustes = []
            # if solicitudHistorial.orden > 2:
            validaciones = validar_aprobaciones_anteriores(
                solicitudHistorial.approval_request_id,
                solicitudHistorial.step_order,
                db,
            )
            if len(validaciones) > 0:
                usuario_disponible = {}
                for aprobacion in validaciones:
                    if not any(
                        u["id_rol_aprobacion_ajuste"] == aprobacion.approval_role_id
                        for u in usuarios_disponibles_ajustes
                    ):
                        usuario_disponible = {
                            "id_rol_aprobacion_ajuste": aprobacion.approval_role_id,
                            "usuario": f"{aprobacion.rol} ({aprobacion.user})",
                            "id_usuario_ajuste": aprobacion.user_id,
                        }
                        usuarios_disponibles_ajustes.append(usuario_disponible)

            content = {
                "usuario_solicito": (
                    True
                    if flujoRuta.step_order == 1
                    and str(user_oid).strip() == str(guid_solicitante).strip()
                    else False
                ),
                "orden_actual": solicitudHistorial.step_order,
                "id_estado_aprobacion_ruta": solicitudHistorial.approval_status_step_id,
                "usuarios_disponibles_ajustes": usuarios_disponibles_ajustes,
                "habilitar_solicitar_ajustes": (
                    False
                    if solicitudHistorial.approval_status_id
                    == ESTADO_APROBACION_AJUSTES
                    and usuario_actual.id == solicitudHistorial.user_id
                    else True
                ),
                "id_estado_solicitud": solicitudHistorial.approval_status_id,
                "asigna_revisor": flujoRuta.assign_reviewer if flujoRuta else False,
            }
            respuesta = ResponseRequest(
                solicitud_exitosa=True, mensaje=json.dumps(content)
            )
        elif (
            solicitudHistorial.approval_status_id == ESTADO_APROBACION_AJUSTES
            and flujoRuta.step_order == 1
            and str(user_oid).strip() == str(guid_solicitante).strip()
        ):
            respuesta.solicitud_exitosa = True
            content = {
                "usuario_solicito": (
                    True
                    if flujoRuta.step_order == 1
                    and str(user_oid).strip() == str(guid_solicitante).strip()
                    else False
                ),
                "orden_actual": flujoRuta.step_order,
            }
            respuesta.mensaje = json.dumps(content)
        else:
            respuesta.solicitud_exitosa = False
            content = {
                "mensaje": "La solicitud de aprobación ya ha sido procesada para el paso correspondiente.",
                "usuario_solicito": False,
            }
            respuesta.mensaje = json.dumps(content)

    return respuesta


def validar_usuarios_disponibles_asignar(
    historial_pendiente, db: Session
) -> list[dict]:
    asignaciones = []
    approval_next_step = ApprovalFlowRepository.obtener_siguientes_pasos(
        historial_pendiente.approval_workflow_id, historial_pendiente.step_order, db
    )

    for aprobacion in approval_next_step:
        asignaciones.append(
            {
                "rol": aprobacion.approval_role.name,
                "rol_id": aprobacion.approval_role_id,
                "users": [
                    {
                        "user_id": user.user.id,
                        "name": " ".join(
                            part
                            for part in [
                                user.user.first_name,
                                user.user.other_name,
                                user.user.last_name,
                                user.user.other_last_name,
                            ]
                            if part
                        ),
                        "email": user.user.email,
                    }
                    for user in aprobacion.approval_role.role_users
                    if user.active is True
                ],
            }
        )

    return asignaciones


def obtener_asignaciones_responsable(
    id_solicitud_aprobacion: int, user_oid: str, db: Session
) -> list[dict]:
    usuario_actual = UsuariosRepository.obtener_por_guid_msft(user_oid, db)
    if not usuario_actual:
        return []

    solicitud = ApprovalRequestsRepository.obtener_solicitud(
        id_solicitud_aprobacion, db
    )
    if not solicitud:
        return []

    pendientes = ApprovalRequestHistoryRepository.obtener_delegacion_revisor(
        id_solicitud_aprobacion, solicitud.approval_workflow_id, db
    )

    asignaciones = []
    for historial, paso, rol in pendientes:
        es_miembro = ApprovalRequestHistoryRepository.usuario_es_miembro_rol(
            rol.approval_role_id, usuario_actual.id, db
        )
        if not es_miembro:
            continue

        usuarios_rol = ApprovalRequestHistoryRepository.listar_usuarios_activos_rol(
            rol.approval_role_id, db
        )
        asignaciones.append(
            {
                "history_id": historial.history_id,
                "approval_role_id": rol.approval_role_id,
                "role_name": rol.name,
                "step_order": paso.step_order,
                "assigned_user_id": historial.user_id,
                "users": [
                    {
                        "user_id": usuario.id,
                        "name": " ".join(
                            part
                            for part in [
                                usuario.first_name,
                                usuario.other_name,
                                usuario.last_name,
                                usuario.other_last_name,
                            ]
                            if part
                        ),
                        "email": usuario.email,
                    }
                    for usuario in usuarios_rol
                ],
            }
        )
    return asignaciones


def asignar_responsable_aprobacion(
    history_id: int, user_id: int, user_oid: str, db: Session
) -> ResponseRequest:
    usuario_actual = UsuariosRepository.obtener_por_guid_msft(user_oid, db)
    if not usuario_actual:
        return ResponseRequest(
            solicitud_exitosa=False, mensaje="Usuario autenticado no encontrado."
        )

    historial = ApprovalRequestHistoryRepository.obtener_historial_por_id(
        history_id, db, bloquear=True
    )
    if not historial or historial.approval_status_id != ESTADO_APROBACION_PENDIENTE:
        return ResponseRequest(
            solicitud_exitosa=False, mensaje="La aprobación ya no está pendiente."
        )

    paso = ApprovalRequestHistoryRepository.obtener_paso_revisor(historial.step_id, db)
    if not paso:
        return ResponseRequest(
            solicitud_exitosa=False, mensaje="Este paso no permite asignar responsable."
        )

    miembro_rol = ApprovalRequestHistoryRepository.usuario_es_miembro_rol(
        historial.approval_role_id, usuario_actual.id, db
    )
    if not miembro_rol:
        return ResponseRequest(
            solicitud_exitosa=False,
            mensaje="No pertenece al rol de aprobación pendiente.",
        )

    usuario_asignado = ApprovalRequestHistoryRepository.usuario_asignable_rol(
        historial.approval_role_id, user_id, db
    )
    if not usuario_asignado:
        return ResponseRequest(
            solicitud_exitosa=False,
            mensaje="El usuario seleccionado no pertenece al rol activo.",
        )

    historial.user_id = usuario_asignado.id
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return ResponseRequest(
        solicitud_exitosa=True,
        mensaje="Responsable asignado correctamente.",
        identity=historial.history_id,
    )


def validar_aprobaciones_anteriores(
    id_solicitud_aprobacion: int, orden: int, db: Session
) -> list[VWApprovalRequestHistory]:
    try:
        aprobaciones_anteriores = ApprovalRequestHistoryRepository.obtener_historial_aprovaciones_previas_pendientes(
            id_solicitud_aprobacion,
            orden,
            [ESTADO_APROBACION_PENDIENTE, ESTADO_APROBACION_AJUSTES],
            db,
        )

        return aprobaciones_anteriores
    except Exception as e:
        logging.error(f"Error al validar aprobaciones anteriores: {e}")
        raise


def marcar_historial_resuelto(
    historial: ApprovalRequestHistory,
    estado_aprobacion: int,
    usuario_actual: Users,
    comentarios: str | None,
    db: Session,
) -> None:
    historial.approval_status_id = estado_aprobacion
    historial.comments = comentarios if comentarios is not None else historial.comments
    historial.approved_at = datetime.now()
    historial.approver_user_id = usuario_actual.id
    historial.approved_by_user = obtener_usuario_aprobo(usuario_actual.id, db)
    historial.user_id = usuario_actual.id


def resolver_destino_ajuste(
    solicitud: ApprovalRequests, accion: AccionSolicitudAprobacion, db: Session
) -> tuple[ApprovalFlowStep | None, int | None, int | None]:
    usuarios_disponibles = obtener_usuarios_disponibles_ajuste(solicitud, db)
    id_rol = accion.id_rol_aprobacion_ajuste or (
        usuarios_disponibles[0]["id_rol_aprobacion_ajuste"]
        if usuarios_disponibles
        else None
    )
    id_usuario = (
        accion.id_usuario_ajuste
        if accion.id_usuario_ajuste is not None
        else (
            usuarios_disponibles[0]["id_usuario_ajuste"]
            if usuarios_disponibles
            else None
        )
    )
    if id_rol is None:
        return None, None, None

    paso = ApprovalFlowRepository.obtener_paso_requiere_ajuste(
        solicitud.approval_workflow_id, id_rol, solicitud.current_step, db
    )
    return paso, id_rol, id_usuario


def orden_paralelo_aprobado(
    pasos_orden: list[ApprovalFlowStep], historial_orden: list[VWApprovalRequestHistory]
) -> bool:
    historial_reciente_por_paso = {}
    for item in historial_orden:
        historial_reciente_por_paso[item.step_id] = item

    return bool(pasos_orden) and all(
        historial_reciente_por_paso.get(paso.step_id)
        and historial_reciente_por_paso[paso.step_id].approval_status_step_id
        in {
            ESTADO_APROBACION_APROBADO,
            ESTADO_APROBACION_FINALIZADO,
        }
        for paso in pasos_orden
    )


def _obtener_asignacion_pendiente_usuario(
    id_solicitud: int,
    id_categoria: int,
    id_usuario: int,
    orden: int,
    id_flujo: int,
    db: Session,
):
    asignaciones = ApprovalRequestHistoryRepository.obtener_ruta_pendiente_usuario(
        id_solicitud, id_categoria, id_usuario, orden, id_flujo, db
    )
    if not asignaciones:
        return None, None
    return asignaciones[0]


def _actualizar_ruta_paralela(
    accion: AccionSolicitudAprobacion,
    id_categoria: int,
    id_usuario: int,
    db: Session,
    identity: int | None,
    solicitud_historial,
    flujo_ruta,
    id_supervisor: int | None,
) -> ResponseRequest:
    respuesta = ResponseRequest(solicitud_exitosa=False)
    solicitud = ApprovalRequestsRepository.obtener_solicitud_bloqueada(
        accion.id_solicitud_aprobacion, db
    )
    if not solicitud:
        respuesta.mensaje = "No se encontró la solicitud de aprobación."
        return respuesta

    orden_solicitado = accion.orden_actual or solicitud.current_step
    flujo_ruta, ruta_pendiente = _obtener_asignacion_pendiente_usuario(
        solicitud.approval_request_id,
        id_categoria,
        id_usuario,
        orden_solicitado,
        solicitud.approval_workflow_id,
        db,
    )
    if not flujo_ruta:
        respuesta.mensaje = (
            "No se encontró una ruta activa para el usuario y orden indicados."
        )
        return respuesta

    orden = flujo_ruta.step_order
    if not ruta_pendiente:
        respuesta.mensaje = "La asignación de aprobación ya fue procesada."
        return respuesta
    if ruta_pendiente.user_id is not None and ruta_pendiente.user_id != id_usuario:
        respuesta.mensaje = "La asignación pendiente no corresponde al usuario."
        return respuesta

    now = datetime.now()
    if accion.tipo_accion == "SOLICITUD_AJUSTADA":
        solicitud_historiales = (
            ApprovalRequestHistoryRepository.obtener_historial_por_solicitud(
                solicitud.approval_request_id, db
            )
        )
        solicitudes_ajuste = [
            item
            for item in solicitud_historiales
            if item.approval_status_id == ESTADO_APROBACION_AJUSTES
            and item.step_order is not None
            and item.step_order > orden
        ]
        if not solicitudes_ajuste:
            respuesta.mensaje = (
                "No existe una solicitud de ajustes pendiente para este orden."
            )
            return respuesta

        ajuste = solicitudes_ajuste[-1]
        solicitud_ajuste_db = ApprovalRequestHistoryRepository.obtener_historial_por_id(
            ajuste.history_id, db
        )
        if not solicitud_ajuste_db:
            respuesta.mensaje = "No se encontró el historial que solicitó los ajustes."
            return respuesta

        ruta_pendiente.approval_status_id = ESTADO_APROBACION_AJUSTES_REALIZADOS
        ruta_pendiente.approved_at = now
        ruta_pendiente.comments = accion.comentarios
        ruta_pendiente.approver_user_id = id_usuario
        ruta_pendiente.approved_by_user = obtener_usuario_aprobo(id_usuario, db)

        paso_revision = ApprovalFlowRepository.obtener_paso(
            solicitud_ajuste_db.step_id, db
        )
        if not paso_revision:
            respuesta.mensaje = (
                "No se encontró el paso de aprobación que solicitó los ajustes."
            )
            db.rollback()
            return respuesta

        solicitud_ajuste_db.approval_status_id = ESTADO_APROBACION_AJUSTES_REALIZADOS
        db.add(
            ApprovalRequestHistory(
                approval_request_id=solicitud.approval_request_id,
                approval_role_id=paso_revision.approval_role_id,
                approval_status_id=ESTADO_APROBACION_PENDIENTE,
                user_id=ajuste.user_id,
                created_at=now,
                received_at=now,
                step_id=paso_revision.step_id,
                state_label=paso_revision.pending_label,
                origin_user_id=ruta_pendiente.user_id,
                origin_approval_rol_id=ruta_pendiente.approval_role_id,
            )
        )
        solicitud.current_step = orden
        solicitud.approval_status_id = ESTADO_APROBACION_PENDIENTE
        db.commit()
        respuesta.solicitud_exitosa = True
        respuesta.mensaje = "EN_PROCESO"
        return respuesta

    if accion.tipo_accion == "AJUSTAR":
        ruta_pendiente.approval_status_id = ESTADO_APROBACION_AJUSTES
        ruta_pendiente.approved_at = now
        ruta_pendiente.comments = accion.comentarios
        ruta_pendiente.approver_user_id = id_usuario
        ruta_pendiente.approved_by_user = obtener_usuario_aprobo(id_usuario, db)
        ruta_pendiente.user_id = id_usuario

        paso_ajuste, id_rol_ajuste, id_usuario_ajuste = resolver_destino_ajuste(
            solicitud, accion, db
        )
        if not paso_ajuste or not id_rol_ajuste:
            db.rollback()
            respuesta.mensaje = (
                "No se encontró un destinatario válido para los ajustes."
            )
            return respuesta

        db.add(
            ApprovalRequestHistory(
                approval_request_id=solicitud.approval_request_id,
                approval_role_id=id_rol_ajuste,
                approval_status_id=ESTADO_APROBACION_PENDIENTE,
                user_id=id_usuario_ajuste,
                created_at=now,
                received_at=now,
                step_id=paso_ajuste.step_id,
                state_label="Ajustar solicitud",
                origin_user_id=ruta_pendiente.user_id,
                origin_approval_rol_id=ruta_pendiente.approval_role_id,
            )
        )
        solicitud.current_step = paso_ajuste.step_order
        solicitud.approval_status_id = ESTADO_APROBACION_AJUSTES
        db.commit()
        respuesta.solicitud_exitosa = True
        respuesta.mensaje = "AJUSTES"
        return respuesta

    if accion.tipo_accion != "APROBAR":
        respuesta.mensaje = "La acción de aprobación no es válida."
        return respuesta

    ruta_pendiente.approval_status_id = ESTADO_APROBACION_APROBADO
    ruta_pendiente.state_label = flujo_ruta.approved_label
    ruta_pendiente.approved_at = now
    ruta_pendiente.comments = accion.comentarios
    ruta_pendiente.approver_user_id = id_usuario
    ruta_pendiente.approved_by_user = obtener_usuario_aprobo(id_usuario, db)
    ruta_pendiente.user_id = id_usuario
    db.flush()

    pasos_orden = ApprovalRequestHistoryRepository.listar_pasos_aprobables_orden(
        solicitud.approval_workflow_id, orden, db
    )
    historial_orden = ApprovalRequestHistoryRepository.obtener_historial_orden(
        solicitud.approval_request_id, orden, db
    )
    todas_aprobadas = orden_paralelo_aprobado(pasos_orden, historial_orden)
    if not todas_aprobadas:
        solicitud.approval_status_id = ESTADO_APROBACION_PENDIENTE
        db.commit()
        respuesta.solicitud_exitosa = True
        respuesta.mensaje = "EN_PROCESO"
        return respuesta

    pasos_siguientes = FlujosAprobacionService.obtener_siguientes_pasos_ruta(
        id_categoria, orden, solicitud.approval_workflow_id, db
    )
    if not pasos_siguientes:
        ruta_pendiente.approval_status_id = ESTADO_APROBACION_FINALIZADO
        solicitud.approval_status_id = ESTADO_APROBACION_FINALIZADO
        db.commit()
        respuesta.solicitud_exitosa = True
        respuesta.mensaje = "RUTA_COMPLETA"
        return respuesta

    siguiente_orden = orden + 1
    solicitud.current_step = siguiente_orden
    solicitud.approval_status_id = ESTADO_APROBACION_PENDIENTE
    for id_rol, id_ruta, es_supervisor, _, _, label_pendiente in pasos_siguientes:
        usuario_asignado = next(
            (
                usuario["user_id"]
                for rol in (accion.roles_asignados or [])
                if rol.get("rol_id") == id_rol
                for usuario in (rol.get("users") or [])
                if usuario.get("user_id") is not None
            ),
            id_supervisor if es_supervisor else None,
        )
        db.add(
            ApprovalRequestHistory(
                approval_request_id=solicitud.approval_request_id,
                approval_role_id=id_rol,
                approval_status_id=ESTADO_APROBACION_PENDIENTE,
                created_at=now,
                received_at=now,
                step_id=id_ruta,
                user_id=usuario_asignado,
                state_label=label_pendiente,
                origin_user_id=ruta_pendiente.user_id,
                origin_approval_rol_id=ruta_pendiente.approval_role_id,
            )
        )
    db.commit()
    respuesta.solicitud_exitosa = True
    respuesta.mensaje = "EN_PROCESO"
    return respuesta


def actualizar_ruta(
    accion: AccionSolicitudAprobacion,
    id_categoria: int,
    id_usuario: int,
    db: Session,
    id_supervisor: int = None,
    identity: int = None,
) -> ResponseRequest:
    respuesta = ResponseRequest(solicitud_exitosa=True)
    id_flujo_aprobacion = 0
    try:
        solicitudHistorial = (
            ApprovalRequestHistoryRepository.obtener_historial_ultima_accion(
                accion.id_solicitud_aprobacion, identity, id_categoria, db
            )
        )
        # orden = solicitudHistorial.orden if accion.tipo_accion != "SOLICITUD_AJUSTADA" else 1
        orden = accion.orden_actual
        flujoRuta = FlujosAprobacionService.obtener_flujo_aprobacion_ruta_orden(
            id_categoria, id_usuario, orden, solicitudHistorial.approval_workflow_id, db
        )
        id_flujo_aprobacion = solicitudHistorial.approval_workflow_id
        flujo_aprobacion = ApprovalFlowRepository.obtener_flujo(id_flujo_aprobacion, db)
        if flujo_aprobacion and flujo_aprobacion.is_parallel_approval:
            return _actualizar_ruta_paralela(
                accion,
                id_categoria,
                id_usuario,
                db,
                identity,
                solicitudHistorial,
                flujoRuta,
                id_supervisor,
            )
        if not flujoRuta:
            respuesta.solicitud_exitosa = False
            respuesta.mensaje = "No se encontró un flujo de aprobación pendiente para la solicitud y usuario proporcionados."
            print(
                "No se encontró un flujo de aprobación pendiente para la solicitud y usuario proporcionados."
            )
        else:
            solicitudRuta = ApprovalRequestHistoryRepository.obtener_ruta(
                accion.id_solicitud_aprobacion, ESTADO_APROBACION_PENDIENTE, db
            )

            if solicitudRuta.step_id != flujoRuta.step_id:
                respuesta.solicitud_exitosa = False
                respuesta.mensaje = "El paso actual del flujo de aprobación no corresponde al usuario que esta realizando la acción."
            else:

                solicitudRuta.approval_status_id = (
                    ESTADO_APROBACION_APROBADO
                    if accion.tipo_accion == "APROBAR"
                    else (
                        ESTADO_APROBACION_AJUSTES_REALIZADOS
                        if accion.tipo_accion == "SOLICITUD_AJUSTADA"
                        else ESTADO_APROBACION_AJUSTES
                    )
                )
                solicitudRuta.state_label = (
                    flujoRuta.approved_label
                    if accion.tipo_accion == "APROBAR"
                    else (
                        flujoRuta.approved_label
                        if accion.tipo_accion == "SOLICITUD_AJUSTADA"
                        else flujoRuta.adjustment_label
                    )
                )
                solicitudRuta.approved_at = datetime.now()
                solicitudRuta.comments = accion.comentarios
                solicitudRuta.user_id = (
                    id_usuario
                    if solicitudRuta.user_id is None
                    else solicitudRuta.user_id
                )
                # solicitudRuta.id_usuarios_mencion = accion.id_usuarios_mencion
                solicitudRuta.user_id = id_usuario
                asignar_usuario_aprobo_si_aplica(solicitudRuta, db)
                db.commit()
                db.refresh(solicitudRuta)
                solicitud = ApprovalRequestsRepository.obtener_solicitud(
                    accion.id_solicitud_aprobacion, db
                )
                if accion.tipo_accion == "APROBAR":
                    # Obtener siguiente paso en la ruta
                    flujoPasosAprobacion = (
                        FlujosAprobacionService.obtener_flujo_aprobacion_pasos(
                            id_flujo_aprobacion, db
                        )
                    )
                    if flujoPasosAprobacion == solicitudHistorial.step_order:
                        # Actualizar estado final de la solicitud de aprobación
                        solicitud.approval_status_id = ESTADO_APROBACION_FINALIZADO
                        solicitudRuta.approval_status_id = ESTADO_APROBACION_FINALIZADO
                        db.commit()
                        db.refresh(solicitud)
                        respuesta.mensaje = "RUTA_COMPLETA"
                    else:
                        # Asignar siguiente paso
                        solicitudHistorial = ApprovalRequestHistoryRepository.obtener_historial_ultima_aprobacion(
                            identity, id_categoria, db
                        )

                        (
                            id_rol_aprobacion,
                            id_ruta,
                            es_supervisor,
                            label_aprobado,
                            label_ajustes,
                            label_pendiente,
                        ) = FlujosAprobacionService.obtener_siguiente_paso_ruta(
                            solicitudHistorial.category_id,
                            solicitudHistorial.step_order,
                            id_flujo_aprobacion,
                            db,
                        )
                        if es_supervisor == False:
                            id_supervisor = None
                        solicitud.current_step = solicitud.current_step + 1
                        solicitud.approval_status_id = ESTADO_APROBACION_PENDIENTE
                        db.commit()
                        db.refresh(solicitud)
                        asignar_siguiente_paso(
                            accion.id_solicitud_aprobacion,
                            id_rol_aprobacion,
                            id_ruta,
                            db,
                            id_supervisor,
                            label_pendiente,
                            solicitudRuta.user_id,
                            solicitudRuta.approval_role_id,
                        )
                        respuesta.mensaje = "EN_PROCESO"
                elif accion.tipo_accion == "AJUSTAR":
                    # Asignar siguiente paso
                    solicitudHistorial = ApprovalRequestHistoryRepository.obtener_historial_ultima_aprobacion(
                        identity, id_categoria, db
                    )

                    paso_actual = 1
                    id_usuario_aprobacion = None
                    if accion.id_usuario_ajuste is not None:
                        id_rol_aprobacion, id_ruta, es_supervisor, orden = (
                            FlujosAprobacionService.obtener_rol_solicitud_ajuste(
                                solicitudHistorial.category_id,
                                id_flujo_aprobacion,
                                accion.id_rol_aprobacion_ajuste,
                                accion.id_usuario_ajuste,
                                db,
                            )
                        )
                        paso_actual = orden
                        id_usuario_aprobacion = accion.id_usuario_ajuste
                    else:
                        (
                            id_rol_aprobacion,
                            id_ruta,
                            es_supervisor,
                            label_aprobado,
                            label_ajustes,
                            label_pendiente,
                        ) = FlujosAprobacionService.obtener_siguiente_paso_ruta(
                            solicitudHistorial.category_id, 0, id_flujo_aprobacion, db
                        )
                    solicitud.current_step = paso_actual
                    solicitud.approval_status_id = ESTADO_APROBACION_AJUSTES
                    db.commit()
                    db.refresh(solicitud)
                    asignar_siguiente_paso(
                        accion.id_solicitud_aprobacion,
                        id_rol_aprobacion,
                        id_ruta,
                        db,
                        id_usuario_aprobacion,
                        "Ajustar solicitud",
                        solicitudRuta.user_id,
                        solicitudRuta.approval_role_id,
                    )
                    respuesta.mensaje = "AJUSTES"
                elif accion.tipo_accion == "SOLICITUD_AJUSTADA":

                    solicitudHistorial = ApprovalRequestHistoryRepository.obtener_historial_ultimas_dos_aprobaciones(
                        identity, id_categoria, db
                    )

                    # db.query(VWApprovalRequestHistory).filter(
                    #     VWApprovalRequestHistory.related_record_id == identity,
                    #     VWApprovalRequestHistory.category_id == id_categoria
                    # ).order_by(VWApprovalRequestHistory.step_order.desc()).limit(2).all()

                    # id_rol_aprobacion, id_ruta = FlujosAprobacionService.obtener_siguiente_paso_ruta(
                    #     solicitudHistorial.id_categoria, 0, id_flujo_aprobacion,  db
                    # )
                    solicitud.approval_status_id = ESTADO_APROBACION_PENDIENTE
                    solicitudHistorial = sorted(
                        solicitudHistorial, key=lambda x: x.step_order
                    )
                    siguientePaso = solicitudHistorial[1]
                    if siguientePaso.is_supervisor == False:
                        id_supervisor = None
                    solicitud.current_step = siguientePaso.step_order
                    db.commit()
                    db.refresh(solicitud)
                    asignar_siguiente_paso(
                        accion.id_solicitud_aprobacion,
                        siguientePaso.approval_role_id,
                        siguientePaso.step_id,
                        db,
                        id_supervisor,
                        "",
                        solicitudRuta.user_id,
                        solicitudRuta.approval_role_id,
                    )
                    respuesta.mensaje = "EN_PROCESO"
                respuesta.solicitud_exitosa = True
        return respuesta
    except Exception as e:
        logging.error(f"Error al actualizar ruta: {e}")
        raise
