import logging
from datetime import datetime, date
from sqlalchemy.orm import Session

from dto.CapacityAssessmentsDTO import (
    CapacityAssessmentsBase,
    CapacityAssessmentsCreate,
    CapacityAssessmentListSP,
)
from dto.ResponseRequest import ResponseRequest
from entity.implementers import Implementers
from entity.capacity_assessments import CapacityAssessments as CapacityAssessmentsEntity
from entity.modalities import Modalities
from entity.pads import Pads
from entity.persons import Persons
from entity.programs import Programs
from repository import CapacityAssessments
from repository import UsuariosRepository
from services import SolicitudesAprobacionService
from services import FlujosAprobacionService
from entity.approval_flow_steps import ApprovalFlowStep
from repository import CapacityAssessments as repo
from exceptions import PruebaCreationError, PruebaNotFoundError
from dto.AccionesSolicitudAprobacionCapacidadDTO import (
    AccionSolicitudAprobacionCapacidad,
)

# NOTIFUCACIONES
from fastapi import BackgroundTasks
from jinja2 import Environment, FileSystemLoader
from entity.users import Users
from services import NotificacionesService
from repository import ApprovalRequestHistoryRepository

CATEGORIA_APROBACION_CAPACITY_ASSESSMENT = "APP_EC"
ID_ESTADO_ENVIADO = 2  # Revisión
ID_ESTADO_AJUSTES = 3  # Solicitud de ajustes
ID_ESTADO_APROBADO = 5  # Aprobado
ID_ESTADO_PENDIENTE_ESTUDIOS_PREVIOS = 7


def obtener_revisores_inicio(program_id: int, pillar_id: int, usuario_guid: str, db: Session) -> dict:
    usuario = UsuariosRepository.obtener_por_guid_msft(usuario_guid.strip(), db)
    if not usuario:
        raise ValueError("Usuario autenticado no encontrado")
    categoria = SolicitudesAprobacionService.obtener_categoria_aprobacion(
        CATEGORIA_APROBACION_CAPACITY_ASSESSMENT, db
    )
    if not categoria:
        raise ValueError("No se encontró la categoría de aprobación de evaluación de capacidades")
    flujo, _, _, paso_inicial, _, _, _ = (
        FlujosAprobacionService.obtener_flujo_aprobacion_x_categoria_x_usuario_inicio_flujo(
            categoria, usuario.id, db, program_id, "PIVA" if pillar_id == 4 else None
        )
    )
    if not flujo or not paso_inicial:
        raise ValueError("No se encontró un flujo de aprobación para el programa y pilar seleccionados")
    paso = db.query(ApprovalFlowStep).filter(ApprovalFlowStep.step_id == paso_inicial).first()
    if not paso:
        raise ValueError("No se encontró el paso inicial del flujo de aprobación")
    if not paso.assign_reviewer:
        return {"asigna_revisor": False, "usuarios": []}

    rol, paso_siguiente, _, _, _, _ = FlujosAprobacionService.obtener_siguiente_paso_ruta(
        categoria, 1, flujo, db
    )
    if not rol or not paso_siguiente:
        raise ValueError("No se encontró el siguiente rol de aprobación")
    usuarios = ApprovalRequestHistoryRepository.listar_usuarios_activos_rol(rol, db)
    return {
        "asigna_revisor": True,
        "paso_id": paso_siguiente,
        "usuarios": [
            {
                "user_id": u.id,
                "name": " ".join(
                    part for part in [u.first_name, u.other_name, u.last_name, u.other_last_name] if part
                ),
                "email": u.email,
            }
            for u in usuarios
        ],
    }


def validar_revisor_inicio(payload: CapacityAssessmentsCreate, usuario_guid: str, db: Session) -> int | None:
    if not payload.enviar_aprobacion or payload.reviewer_user_id is None:
        return None
    if not payload.program_id or not payload.pillar_id:
        raise ValueError("Seleccione un programa y un pilar para asignar el revisor")
    flujo = obtener_revisores_inicio(payload.program_id, payload.pillar_id, usuario_guid, db)
    if not flujo["asigna_revisor"] or not any(
        u["user_id"] == payload.reviewer_user_id for u in flujo["usuarios"]
    ):
        raise ValueError("El revisor seleccionado no pertenece al siguiente rol de aprobación")
    return flujo["paso_id"]


def listar(db: Session) -> list[CapacityAssessmentsBase]:
    capacidades = CapacityAssessments.listar(db)
    return [
        CapacityAssessmentsBase(
            id=int(c.id),
            name=c.name,
            observation=c.observation,
            approximate_value=c.approximate_value,
            guid=c.guid,
            user_session=c.user_session,
            create_date=c.create_date,
            policy_approval_date=c.policy_approval_date,
            end_date=c.end_date,
            start_date=c.start_date,
            codigo=c.code,
            document_signature_date=c.document_signature_date,
            capacity_assessments_state=(
                c.capacity_assessments_state.state
                if c.capacity_assessments_state
                else None
            ),
            implementer=c.implementer.acronym if c.implementer else None,
            modalitie=c.modalitie.name if c.modalitie else None,
            person=c.person.email if c.person else None,
            pid=c.pid.name if c.pid else None,
            programa=c.programa.name if c.programa else None,
            aproval_request=c.approval_request.name if c.approval_request else None,
            approval_request_id=c.approval_request_id,
            program_id=c.program_id,
            pid_id=c.pid_id,
            implementer_id=c.implementer_id,
            persons_id=c.persons_id,
            capacity_assessments_states_id=c.capacity_assessments_states_id,
            modality_id=c.modality_id,
            url_sharepoint_ec=c.url_sharepoint_ec,
            pillar_id=c.pillar_id,
            pillar=c.pillar.name if c.pillar else None,
            is_deleted=c.is_deleted,
        )
        for c in capacidades
    ]


def obtener_por_id(id: int, db: Session) -> CapacityAssessmentsBase | None:
    c = CapacityAssessments.obtener_por_id(id, db)
    if not c:
        return None
    return CapacityAssessmentsBase(
        id=int(c.id),
        name=c.name,
        observation=c.observation,
        approximate_value=c.approximate_value,
        guid=c.guid,
        user_session=c.user_session,
        create_date=c.create_date,
        policy_approval_date=c.policy_approval_date,
        end_date=c.end_date,
        start_date=c.start_date,
        codigo=c.code,
        document_signature_date=c.document_signature_date,
        capacity_assessments_state=c.capacity_assessments_state.state,
        implementer=c.implementer.acronym,
        modalitie=c.modalitie.name,
        person=c.person.email,
        pid=c.pid.name,
        programa=c.programa.name,
        program_id=c.program_id,
        pid_id=c.pid_id,
        implementer_id=c.implementer_id,
        persons_id=c.persons_id,
        capacity_assessments_states_id=c.capacity_assessments_states_id,
        modality_id=c.modality_id,
        approval_request_id=c.approval_request_id,
        pillar_id=c.pillar_id,
        pillar=c.pillar.name if c.pillar else None,
        is_deleted=c.is_deleted,
    )


def crear(
    capacity_assessment: CapacityAssessmentsCreate,
    db: Session,
    usuario_guid: str,
    background_tasks: BackgroundTasks,
) -> ResponseRequest:
    respuesta = ResponseRequest(solicitud_exitosa=True)
    try:
        usuario = UsuariosRepository.obtener_por_guid_msft(usuario_guid.strip(), db)
        print("usuario", usuario)
        if not usuario:
            raise Exception("Usuario no encontrado")
        paso_revisor = validar_revisor_inicio(capacity_assessment, usuario_guid, db)
        existe_capacidad = CapacityAssessments.obtener_por_nombre(
            capacity_assessment.name or "", db
        )
        if existe_capacidad:
            return ResponseRequest(
                mensaje="Ya existe una evaluación de capacidad con ese nombre",
                solicitud_exitosa=False,
            )

        nueva_capacidad = CapacityAssessmentsEntity()
        nueva_capacidad.name = capacity_assessment.name
        nueva_capacidad.code = capacity_assessment.code
        nueva_capacidad.observation = capacity_assessment.observation
        nueva_capacidad.approximate_value = capacity_assessment.approximate_value
        nueva_capacidad.user_session = usuario.id
        nueva_capacidad.create_date = datetime.now()
        nueva_capacidad.policy_approval_date = capacity_assessment.policy_approval_date
        nueva_capacidad.document_signature_date = (
            capacity_assessment.document_signature_date
        )
        nueva_capacidad.start_date = capacity_assessment.start_date
        nueva_capacidad.end_date = capacity_assessment.end_date
        nueva_capacidad.program_id = capacity_assessment.program_id
        nueva_capacidad.pid_id = capacity_assessment.pid_id
        nueva_capacidad.implementer_id = capacity_assessment.implementer_id
        nueva_capacidad.persons_id = capacity_assessment.persons_id
        nueva_capacidad.capacity_assessments_states_id = (
            capacity_assessment.capacity_assessments_states_id
        )
        nueva_capacidad.modality_id = capacity_assessment.modality_id
        nueva_capacidad.approval_request_id = capacity_assessment.approval_request_id
        nueva_capacidad.pillar_id = capacity_assessment.pillar_id

        # print('usuario', capacity_assessment.user_session)
        db.add(nueva_capacidad)
        db.commit()
        db.refresh(nueva_capacidad)

        id_categoria_aprobacion = (
            SolicitudesAprobacionService.obtener_categoria_aprobacion(
                CATEGORIA_APROBACION_CAPACITY_ASSESSMENT, db
            )
        )
        if not id_categoria_aprobacion:
            raise Exception(
                f"No se encontró la categoría de aprobación con el código {CATEGORIA_APROBACION_CAPACITY_ASSESSMENT}"
            )

        usuario_lider_pilar = UsuariosRepository.obtener_por_person_id(
            nueva_capacidad.pillar.person_id, db
        )


        if capacity_assessment.enviar_aprobacion:
            id_solicitud_aprobacion = (
                SolicitudesAprobacionService.crear_solicitud_aprobacion(
                    id_categoria_aprobacion,
                    nueva_capacidad.id,
                    usuario.id,
                    nueva_capacidad.guid,
                    db,
                    None,
                    id_programa=capacity_assessment.program_id,
                    regla="PIVA" if capacity_assessment.pillar_id == 4 else None,
                    id_revisor=capacity_assessment.reviewer_user_id if paso_revisor else None,
                    id_paso_revisor=paso_revisor,
                )
            )

            nueva_capacidad.approval_request_id = id_solicitud_aprobacion
            nueva_capacidad.capacity_assessments_states_id = 2
        
        db.commit()
        db.refresh(nueva_capacidad)

        historialAprobacionSolicitud = SolicitudesAprobacionService.obtener_solicitud_aprobacion_por_id_asociado_id_categoria(
            nueva_capacidad.id, id_categoria_aprobacion, db
        )

        template_data = {
            "codigo": nueva_capacidad.code,
            "name": nueva_capacidad.name,
            "estado": "Enviado a aprobación",
            "person": (
                " ".join(
                    p
                    for p in [
                        nueva_capacidad.person.first_name,
                        nueva_capacidad.person.other_name,
                        nueva_capacidad.person.last_name,
                        nueva_capacidad.person.other_last_name,
                    ]
                    if p
                )
                if nueva_capacidad.person
                else None
            ),
            "implementer": (
                nueva_capacidad.implementer.acronym
                if nueva_capacidad.implementer
                else None
            ),
            "programa": (
                nueva_capacidad.programa.name if nueva_capacidad.programa else None
            ),
            "pid": nueva_capacidad.pid.name if nueva_capacidad.pid else None,
            "modalitie": (
                nueva_capacidad.modalitie.name if nueva_capacidad.modalitie else None
            ),
            "approximate_value": nueva_capacidad.approximate_value,
            "policy_approval_date": nueva_capacidad.policy_approval_date,
            "document_signature_date": nueva_capacidad.document_signature_date,
            "start_date": nueva_capacidad.start_date,
            "end_date": nueva_capacidad.end_date,
            "observation": nueva_capacidad.observation,
            "url_sharepoint_ec": nueva_capacidad.url_sharepoint_ec,
            "comentarios": "",
            "historialAprobacionSolicitud": historialAprobacionSolicitud,
        }

        env = Environment(loader=FileSystemLoader(""))
        template = env.get_template("templates/notificacion_eva_capacidades.html")
        html_out = template.render(**template_data)

        destinatarios = []
        if nueva_capacidad.persons_id:
            persona = (
                db.query(Persons)
                .filter(Persons.id == nueva_capacidad.persons_id)
                .first()
            )
            if persona and persona.email:
                destinatarios.append(persona.email)
        if usuario.email and usuario.email not in destinatarios:
            destinatarios.append(usuario.email)

        try:
            for correo in obtener_correos_siguiente_paso(id_solicitud_aprobacion, db):
                if correo not in destinatarios:
                    destinatarios.append(correo)
        except Exception as e:
            logging.error(f"Error al obtener correos del siguiente paso: {e}")

        to_recipients = [
            {"emailAddress": {"address": correo}} for correo in destinatarios
        ]

        if to_recipients:
            background_tasks.add_task(
                NotificacionesService.solicitud_viaje,
                f"Solicitud de evaluación de capacidades {nueva_capacidad.code} enviada por aprobación",
                to_recipients,
                html_out,
                "",
                "",
                db,
            )

        respuesta.identity = nueva_capacidad.id
        respuesta.mensaje = "Evaluación de capacidades creado exitosamente"
        return respuesta

    except Exception as e:
        logging.error(f"Error al crear evaluación de capacidades: {e}")
        print("el error es:", e)
        db.rollback()
        return ResponseRequest(solicitud_exitosa=False, mensaje=str(e))


def obtener_por_guid(guid: str, db: Session) -> CapacityAssessmentsBase | None:
    c = CapacityAssessments.obtener_por_guid(guid, db)
    if not c:
        return None
    return CapacityAssessmentsBase(
        id=int(c.id),
        name=c.name,
        observation=c.observation,
        approximate_value=c.approximate_value,
        guid=c.guid,
        user_session=c.user_session,
        create_date=c.create_date,
        policy_approval_date=c.policy_approval_date,
        end_date=c.end_date,
        start_date=c.start_date,
        codigo=c.code,
        document_signature_date=c.document_signature_date,
        capacity_assessments_state=(
            c.capacity_assessments_state.state if c.capacity_assessments_state else None
        ),
        implementer=c.implementer.acronym if c.implementer else None,
        implementer_type=(
            c.implementer.implementer_type.name
            if c.implementer and c.implementer.implementer_type
            else None
        ),
        # person=c.person.email if c.person else None,
        person=(
            " ".join(
                p
                for p in [
                    c.person.first_name,
                    c.person.other_name,
                    c.person.last_name,
                    c.person.other_last_name,
                ]
                if p
            )
            if c.person
            else None
        ),
        pid=c.pid.name if c.pid else None,
        programa=c.programa.name if c.programa else None,
        aproval_request=c.approval_request.name if c.approval_request else None,
        approval_request_id=c.approval_request_id,
        program_id=c.program_id,
        pid_id=c.pid_id,
        implementer_id=c.implementer_id,
        persons_id=c.persons_id,
        capacity_assessments_states_id=c.capacity_assessments_states_id,
        modality_id=c.modality_id if c.modality_id else None,
        url_sharepoint_ec=c.url_sharepoint_ec,
        pillar_id=c.pillar_id,
        pillar=c.pillar.name if c.pillar else None,
        is_deleted=c.is_deleted,
    )


def listar_capacity_assessments_por_usuario_sp(
    db: Session,
    usuario_guid: str,
    page: int,
    estado: list[int],
    filtro: str,
    programa: int = -1,
) -> list[CapacityAssessmentListSP]:
    try:
        return repo.listar_capacity_assessments_por_usuario_sp(
            usuario_guid, db, page, estado, filtro, programa
        )
    except Exception as e:
        logging.error(f"Failed to list capacity assessments: {str(e)}")
        raise PruebaNotFoundError(str(e))


def procesar_accion_solicitud_aprobacion(
    accion: AccionSolicitudAprobacionCapacidad,
    usuario_guid: str,
    id_categoria: int,
    db: Session,
    background_tasks: BackgroundTasks,
) -> ResponseRequest:
    try:
        usuario = UsuariosRepository.obtener_por_guid_msft(usuario_guid.strip(), db)
        if not usuario:
            print("Usuario no encontrado")
            raise Exception("Usuario no encontrado")

        respuesta = SolicitudesAprobacionService.actualizar_ruta(
            accion,
            id_categoria,
            usuario.id,
            db,
            id_supervisor=None,
            identity=accion.id_evaluacion,
        )

        if respuesta.solicitud_exitosa:
            evaluacion_db = CapacityAssessments.obtener_por_id(accion.id_evaluacion, db)

            if respuesta.mensaje == "RUTA_COMPLETA":
                evaluacion_db.capacity_assessments_states_id = (
                    ID_ESTADO_PENDIENTE_ESTUDIOS_PREVIOS
                )

            elif respuesta.mensaje == "EN_PROCESO":
                evaluacion_db.capacity_assessments_states_id = ID_ESTADO_ENVIADO

            elif respuesta.mensaje == "AJUSTES":
                evaluacion_db.capacity_assessments_states_id = ID_ESTADO_AJUSTES

            db.commit()
            db.refresh(evaluacion_db)

            nombres_estado = {
                ID_ESTADO_PENDIENTE_ESTUDIOS_PREVIOS: "Aprobado - Pendiente estudios previos",
                ID_ESTADO_ENVIADO: "En revisión",
                ID_ESTADO_AJUSTES: "Solicitud de ajustes",
            }
            estado_nombre = nombres_estado.get(
                evaluacion_db.capacity_assessments_states_id, ""
            )
            historialAprobacionSolicitud = SolicitudesAprobacionService.obtener_solicitud_aprobacion_por_id_asociado_id_categoria(
                evaluacion_db.id, id_categoria, db
            )

            template_data = {
                "codigo": evaluacion_db.code,
                "name": evaluacion_db.name,
                "estado": estado_nombre,
                "person": (
                    " ".join(
                        p
                        for p in [
                            evaluacion_db.person.first_name,
                            evaluacion_db.person.other_name,
                            evaluacion_db.person.last_name,
                            evaluacion_db.person.other_last_name,
                        ]
                        if p
                    )
                    if evaluacion_db.person
                    else None
                ),
                "implementer": (
                    evaluacion_db.implementer.acronym
                    if evaluacion_db.implementer
                    else None
                ),
                "programa": (
                    evaluacion_db.programa.name if evaluacion_db.programa else None
                ),
                "pid": evaluacion_db.pid.name if evaluacion_db.pid else None,
                "modalitie": (
                    evaluacion_db.modalitie.name if evaluacion_db.modalitie else None
                ),
                "approximate_value": evaluacion_db.approximate_value,
                "policy_approval_date": evaluacion_db.policy_approval_date,
                "document_signature_date": evaluacion_db.document_signature_date,
                "start_date": evaluacion_db.start_date,
                "end_date": evaluacion_db.end_date,
                "observation": evaluacion_db.observation,
                "url_sharepoint_ec": evaluacion_db.url_sharepoint_ec,
                "comentarios": getattr(accion, "comentarios", ""),
                "historialAprobacionSolicitud": historialAprobacionSolicitud,
            }

            env = Environment(loader=FileSystemLoader(""))
            template = env.get_template("templates/notificacion_eva_capacidades.html")
            html_out = template.render(**template_data)

            destinatarios: list[str] = []

            # Persona responsable
            if evaluacion_db.persons_id:
                persona = (
                    db.query(Persons)
                    .filter(Persons.id == evaluacion_db.persons_id)
                    .first()
                )
                if persona and persona.email:
                    destinatarios.append(persona.email)

            # Solicitante (quien creó la evaluación)
            solicitante = UsuariosRepository.obtener_usuario_por_id(
                [evaluacion_db.user_session], db
            )
            if (
                solicitante
                and solicitante[0].email
                and solicitante[0].email not in destinatarios
            ):
                destinatarios.append(solicitante[0].email)

            # Siguiente paso: aprobadores pendientes, o destinatario de los ajustes

            if respuesta.mensaje in ("EN_PROCESO", "AJUSTES"):
                try:
                    for correo in obtener_correos_siguiente_paso(
                        accion.id_solicitud_aprobacion, db
                    ):
                        if correo not in destinatarios:
                            destinatarios.append(correo)
                except Exception as e:
                    logging.error(f"Error al obtener correos del siguiente paso: {e}")

            to_recipients = [
                {"emailAddress": {"address": correo}} for correo in destinatarios
            ]

            if to_recipients:
                background_tasks.add_task(
                    NotificacionesService.solicitud_viaje,
                    f"Evaluación de capacidades {evaluacion_db.code} - {estado_nombre}",
                    to_recipients,
                    html_out,
                    "",
                    "",
                    db
                )

        return respuesta
    except Exception as e:
        logging.error(f"Error al procesar acción de aprobación: {e}")
        return ResponseRequest(solicitud_exitosa=False, mensaje=str(e))


def actualizar(
    id: int,
    payload: CapacityAssessmentsCreate,
    db: Session,
    usuario_guid: str,
    background_tasks: BackgroundTasks,
) -> ResponseRequest:
    try:
        usuario = UsuariosRepository.obtener_por_guid_msft(usuario_guid.strip(), db)
        if not usuario:
            raise Exception("Usuario no encontrado")

        registro = (
            db.query(CapacityAssessmentsEntity)
            .filter(CapacityAssessmentsEntity.id == id)
            .first()
        )
        if not registro:
            return ResponseRequest(
                solicitud_exitosa=False,
                mensaje="Evaluación de capacidades no encontrada",
            )

        paso_revisor = validar_revisor_inicio(payload, usuario_guid, db)
        registro.name = payload.name
        registro.code = payload.code
        registro.observation = payload.observation
        registro.approximate_value = payload.approximate_value
        registro.policy_approval_date = payload.policy_approval_date
        registro.document_signature_date = payload.document_signature_date
        registro.start_date = payload.start_date
        registro.end_date = payload.end_date
        registro.program_id = payload.program_id
        registro.pid_id = payload.pid_id
        registro.implementer_id = payload.implementer_id
        registro.persons_id = payload.persons_id
        registro.capacity_assessments_states_id = payload.capacity_assessments_states_id
        registro.modality_id = payload.modality_id
        registro.pillar_id = payload.pillar_id
        registro.is_deleted = payload.is_deleted

        db.commit()
        db.refresh(registro)

        if payload.enviar_aprobacion:
            registro.capacity_assessments_states_id = ID_ESTADO_ENVIADO
            id_categoria_aprobacion = (
                SolicitudesAprobacionService.obtener_categoria_aprobacion(
                    CATEGORIA_APROBACION_CAPACITY_ASSESSMENT, db
                )
            )
            if not id_categoria_aprobacion:
                raise Exception(
                    f"No se encontró la categoría de aprobación con el código {CATEGORIA_APROBACION_CAPACITY_ASSESSMENT}"
                )

            id_solicitud_aprobacion = (
                SolicitudesAprobacionService.crear_solicitud_aprobacion(
                    id_categoria_aprobacion,
                    registro.id,
                    usuario.id,
                    registro.code,
                    db,
                    id_programa=registro.program_id,
                    regla="PIVA" if payload.pillar_id == 4 else None,
                    id_revisor=payload.reviewer_user_id if paso_revisor else None,
                    id_paso_revisor=paso_revisor,
                )
            )

            registro.approval_request_id = id_solicitud_aprobacion
            

            programa = (
                db.query(Programs).filter(Programs.id == registro.program_id).first()
                if registro.program_id
                else None
            )
            pad = (
                db.query(Pads).filter(Pads.id == registro.pid_id).first()
                if registro.pid_id
                else None
            )
            implementadora = (
                db.query(Implementers)
                .filter(Implementers.id == registro.implementer_id)
                .first()
                if registro.implementer_id
                else None
            )
            modalidad = (
                db.query(Modalities)
                .filter(Modalities.id == registro.modality_id)
                .first()
                if registro.modality_id
                else None
            )
            persona = (
                db.query(Persons).filter(Persons.id == registro.persons_id).first()
                if registro.persons_id
                else None
            )
            historialAprobacionSolicitud = SolicitudesAprobacionService.obtener_solicitud_aprobacion_por_id_asociado_id_categoria(
                registro.id, id_categoria_aprobacion, db
            )

            template_data = {
                "codigo": registro.code,
                "name": registro.name,
                "estado": "Enviado a aprobación",
                "person": (
                    " ".join(
                        p
                        for p in [
                            persona.first_name,
                            persona.other_name,
                            persona.last_name,
                            persona.other_last_name,
                        ]
                        if p
                    )
                    if persona
                    else None
                ),
                "implementer": implementadora.acronym if implementadora else None,
                "programa": programa.name if programa else None,
                "pid": pad.name if pad else None,
                "modalitie": modalidad.name if modalidad else None,
                "approximate_value": registro.approximate_value,
                "policy_approval_date": registro.policy_approval_date,
                "document_signature_date": registro.document_signature_date,
                "start_date": registro.start_date,
                "end_date": registro.end_date,
                "observation": registro.observation,
                "url_sharepoint_ec": registro.url_sharepoint_ec,
                "comentarios": "",
                "historialAprobacionSolicitud": historialAprobacionSolicitud,
            }

            env = Environment(loader=FileSystemLoader(""))
            template = env.get_template("templates/notificacion_eva_capacidades.html")
            html_out = template.render(**template_data)

            destinatarios: list[str] = []
            if persona and persona.email:
                destinatarios.append(persona.email)
            if usuario.email and usuario.email not in destinatarios:
                destinatarios.append(usuario.email)

            # Primer aprobador del flujo
            try:
                for correo in obtener_correos_siguiente_paso(
                    id_solicitud_aprobacion, db
                ):
                    if correo not in destinatarios:
                        destinatarios.append(correo)
            except Exception as e:
                logging.error(f"Error al obtener correos del siguiente paso: {e}")

            to_recipients = [
                {"emailAddress": {"address": correo}} for correo in destinatarios
            ]

            if to_recipients:
                background_tasks.add_task(
                    NotificacionesService.solicitud_viaje,
                    f"Evaluación de capacidades {registro.code} enviada por aprobación",
                    to_recipients,
                    html_out,
                    "",
                    "",
                    db,
                )
        db.commit()
        db.refresh(registro)
        return ResponseRequest(
            solicitud_exitosa=True,
            mensaje="Evaluación de capacidades actualizada exitosamente",
            identity=registro.id,
        )
    except Exception as e:
        db.rollback()
        logging.error(f"Error al actualizar evaluación de capacidades: {e}")
        return ResponseRequest(solicitud_exitosa=False, mensaje=str(e))


def actualizar_url_sharepoint(
    guid: str, url: str | None, db: Session
) -> ResponseRequest:
    try:
        registro = CapacityAssessments.obtener_por_guid(guid, db)
        if not registro:
            return ResponseRequest(
                solicitud_exitosa=False, mensaje="Evaluación no encontrada"
            )

        registro.url_sharepoint_ec = url.strip() if url and url.strip() else None
        db.commit()
        return ResponseRequest(
            solicitud_exitosa=True, mensaje="URL actualizada", identity=registro.id
        )
    except Exception as e:
        db.rollback()
        logging.error(f"Error al actualizar URL SharePoint: {e}")
        return ResponseRequest(solicitud_exitosa=False, mensaje=str(e))


def obtener_correos_siguiente_paso(
    id_solicitud_aprobacion: int, db: Session
) -> list[str]:
    correos: list[str] = []
    pendientes = ApprovalRequestHistoryRepository.obtener_historiales_pendientes(
        id_solicitud_aprobacion, db
    )
    for pendiente in pendientes:
        if pendiente.user_id:
            usuarios = UsuariosRepository.obtener_usuario_por_id(
                [pendiente.user_id], db
            )
        else:
            usuarios = ApprovalRequestHistoryRepository.listar_usuarios_activos_rol(
                pendiente.approval_role_id, db
            )
        for u in usuarios or []:
            if u.email and u.email not in correos:
                correos.append(u.email)
    return correos


def obtener_historial_aprobacion_notificacion(id_evaluacion: int, db: Session) -> list:

    try:
        id_categoria = SolicitudesAprobacionService.obtener_categoria_aprobacion(
            CATEGORIA_APROBACION_CAPACITY_ASSESSMENT, db
        )
        return (
            SolicitudesAprobacionService.obtener_solicitud_aprobacion_por_id_asociado_id_categoria(
                id_evaluacion, id_categoria, db
            )
            or []
        )
    except Exception as e:
        logging.error(
            f"Error al obtener historial de aprobación para notificación: {e}"
        )
        return []


def actualizar_estado(
    id: int, db: Session, usuario_guid: str, confirmar: bool = True
) -> ResponseRequest:
    try:
        usuario = UsuariosRepository.obtener_por_guid_msft(usuario_guid.strip(), db)
        if not usuario:
            raise Exception("Usuario no encontrado")

        registro = (
            db.query(CapacityAssessmentsEntity)
            .filter(CapacityAssessmentsEntity.id == id)
            .first()
        )
        if not registro:
            return ResponseRequest(
                solicitud_exitosa=False,
                mensaje="Evaluación de capacidades no encontrada",
            )

        registro.capacity_assessments_states_id = 10

        if confirmar:
            db.commit()
            db.refresh(registro)
        else:
            db.flush()

        return ResponseRequest(
            solicitud_exitosa=True,
            mensaje="Evaluación de capacidades actualizada exitosamente",
            identity=registro.id,
        )
    except Exception as e:
        db.rollback()
        logging.error(f"Error al actualizar evaluación de capacidades: {e}")
        return ResponseRequest(solicitud_exitosa=False, mensaje=str(e))


def codigo_numero_mayor(db: Session):

    try:
        numero = CapacityAssessments.codigo_numero_mayor(db)
        if not numero:
            raise RuntimeError("No se pudo obtener el consecutivo de evaluación")

        return ResponseRequest(
            solicitud_exitosa=True,
            mensaje="{}".format(numero.max_consecutivo),
            identity=numero.max_consecutivo,
        )
    except Exception as e:

        logging.error(f"Error al obtener número mayor del código {e}")
        return ResponseRequest(solicitud_exitosa=False, mensaje=str(e))
