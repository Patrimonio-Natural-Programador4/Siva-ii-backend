# SERVICE ESTUDIOS PREVIOS

import logging
import uuid
from datetime import datetime, date
from sqlalchemy.orm import Session

from dto.AccionesSolicitudAprobacionCapacidadDTO import (
    AccionSolicitudAprobacionCapacidad,
)
from dto.AccionesSolicitudAprobacionDTO import AccionSolicitudAprobacion
from dto.PreviousStudiesDTO import (
    PreviousStudiesBase,
    PreviousStudiesCreate,
    PreviousStudiesListDTO,
)
from dto.ResponseRequest import ResponseRequest
from entity.implementers import Implementers
from entity.persons import Persons
from entity.previous_studies import PreviousStudies as PreviousStudiesEntity
from entity.risks import Risks
from exceptions import PruebaNotFoundError
from repository import (
    AgreementRepository,
    AgreementsProductsRepository,
    PreviousStudiesRepository,
    UsuariosRepository,
)
from services import AgreementCoreService, PreviousStudiesService
from services import SolicitudesAprobacionService

# NOTIFUCACIONES
from fastapi import BackgroundTasks
from jinja2 import Environment, FileSystemLoader
from entity.users import Users
from services import NotificacionesService
from services.PreviousStudiesDocumentService import generar_formato_ep
from dto.agreementDTO import AgreementsCreateBase
from services import AgreementssService
from services import AgreementsProductsService
from services import DisbursementsService
from services.PreviousStudiesDocumentService import (
    construir_objetivos_actividades_productos,
    generar_formato_ep,
)
from num2words import num2words
from dto.CapacityAssessmentsDTO import CapacityAssessmentsCreate
from services import CapacityAssessments
from services import AportesEiService
from services import EjecucionAportesService, FuentesService
from entity.regions import Regions

CATEGORIA_APROBACION_previous_studies = "APP_EP"  # APP_EP
ID_ESTADO_REVISION = 2  # Revisión
ID_ESTADO_AJUSTES = 3  # Solicitud de ajustes
ID_ESTADO_APROBADO = 5  # Aprobado


def _obtener_depto_id(region_id: int | None, db: Session) -> int | None:
    if not region_id:
        return None
    municipio = db.get(Regions, region_id)
    return municipio.region_id if municipio else None


def listar(db: Session) -> list[PreviousStudiesBase]:
    estudios = PreviousStudiesRepository.listar(db)
    return [
        PreviousStudiesBase(
            id=int(e.id),
            precedents=e.precedents,
            justification=e.justification,
            scope=e.scope,
            overall_objective=e.overall_objective,
            term=e.term,
            obligations=e.obligations,
            supervisor=e.supervisor,
            contact_ei=e.contact_ei,
            participants_ei=e.participants_ei,
            user_session=e.user_session,
            create_date=e.create_date,
            total_value=e.total_value,
            contributions_ei=e.contributions_ei,
            total_value_executes_fpn=e.total_value_executes_fpn,
            total_value_executes_ei=e.total_value_executes_ei,
            contributions_fpn=e.contributions_fpn,
            estimated_term=e.estimated_term,
            modality_id=e.modality_id,
            modality=e.modality.name if e.modality else None,
            agreement_type_id=e.agreement_type_id,
            agreement_type=e.agreement_type.name if e.agreement_type else None,
            previous_studies_states_id=e.previous_studies_states_id,
            prev_studies_state=(
                e.prev_studies_state.state if e.prev_studies_state else None
            ),
            approval_request_id=e.approval_request_id,
            guid=e.guid,  # <-- agregado
            app_request=e.app_request.name if e.app_request else None,
            implementer_id=e.implementer_id,
            implementers=(
                e.implementers.acronym
                if (e.implementers and hasattr(e.implementers, "acronym"))
                else None
            ),
            persons_id=e.persons_id,
            persons=(
                " ".join(
                    p
                    for p in [
                        e.persons.first_name,
                        e.persons.other_name,
                        e.persons.last_name,
                        e.persons.other_last_name,
                    ]
                    if p
                )
                if e.persons
                else None
            ),
            capacity_assessment_id=e.capacity_assessment_id,
            capacity_assessment=(
                e.capacity_assessment.name if e.capacity_assessment else None
            ),
            program_id=e.program_id,
            programs=e.programs.description if e.programs else None,
            codde=e.code,
            region_id=e.region_id,
        )
        for e in estudios
    ]


def obtener_est_previo_por_id(id: int, db: Session) -> PreviousStudiesBase | None:
    e = PreviousStudiesRepository.obtener_por_id(id, db)
    if not e:
        return None
    return PreviousStudiesBase(
        id=int(e.id),
        precedents=e.precedents,
        justification=e.justification,
        scope=e.scope,
        overall_objective=e.overall_objective,
        term=e.term,
        obligations=e.obligations,
        supervisor=e.supervisor,
        contact_ei=e.contact_ei,
        participants_ei=e.participants_ei,
        user_session=e.user_session,
        create_date=e.create_date,
        total_value=e.total_value,
        contributions_ei=e.contributions_ei,
        total_value_executes_fpn=e.total_value_executes_fpn,
        total_value_executes_ei=e.total_value_executes_ei,
        contributions_fpn=e.contributions_fpn,
        estimated_term=e.estimated_term,
        modality_id=e.modality_id,
        modality=e.modality.name if e.modality else None,
        agreement_type_id=e.agreement_type_id,
        agreement_type=e.agreement_type.name if e.agreement_type else None,
        previous_studies_states_id=e.previous_studies_states_id,
        prev_studies_state=e.prev_studies_state.state if e.prev_studies_state else None,
        approval_request_id=e.approval_request_id,
        guid=e.guid,  # <-- agregado
        app_request=e.app_request.name if e.app_request else None,
        implementer_id=e.implementer_id,
        implementers=(
            e.implementers.acronym
            if (e.implementers and hasattr(e.implementers, "acronym"))
            else None
        ),
        persons_id=e.persons_id,
        persons=(
            " ".join(
                p
                for p in [
                    e.persons.first_name,
                    e.persons.other_name,
                    e.persons.last_name,
                    e.persons.other_last_name,
                ]
                if p
            )
            if e.persons
            else None
        ),
        capacity_assessment_id=e.capacity_assessment_id,
        capacity_assessment_guid=(
            e.capacity_assessment.guid if e.capacity_assessment else None
        ),
        capacity_implementer_id=(
            getattr(e.capacity_assessment, "implementer_id", None) or e.implementer_id
        ),
        capacity_implementer_name=(
            e.capacity_assessment.implementer.acronym
            if getattr(e.capacity_assessment, "implementer", None)
            else e.implementers.acronym if e.implementers else None
        ),
        capacity_assessment=(
            e.capacity_assessment.name if e.capacity_assessment else None
        ),
        program_id=e.program_id,
        programs=e.programs.description if e.programs else None,
        codde=e.code,
        aportes_ei=AportesEiService.obtener(e.id, db),
        aportes_fpn=FuentesService.obtener_aportes(e.id, db),
        ejecucion_aportes=EjecucionAportesService.obtener(e.id, db),
        department=e.department,
        municipality=e.municipality,
        village=e.village,
        have_aatis=e.have_aatis,
        aatis=e.aatis,
        councils=e.councils,
        resguardo=e.resguardo,
    )


def crearEstudioPrevio(
    previous_studies: PreviousStudiesCreate,
    db: Session,
    usuario_guid: str,
    background_tasks: BackgroundTasks,
) -> ResponseRequest:  # background_tasks
    respuesta = ResponseRequest(solicitud_exitosa=True)
    try:

        # print("previous_studies create  aquiii " , previous_studies)
        usuario = UsuariosRepository.obtener_por_guid_msft(usuario_guid.strip(), db)
        if not usuario:
            raise Exception("Usuario no encontrado")

        if previous_studies.capacity_assessment_id:
            existe_estudio = (
                db.query(PreviousStudiesEntity)
                .filter(
                    PreviousStudiesEntity.capacity_assessment_id
                    == previous_studies.capacity_assessment_id
                )
                .first()
            )
            if existe_estudio:
                return ResponseRequest(
                    solicitud_exitosa=False,
                    mensaje=f"Esta evaluación de capacidades ya tiene un estudio previo ({existe_estudio.code})",
                )
        fecha_actual = date.today()
        estudios_previos = PreviousStudiesRepository.numero_estudios_previos(db)

        nuevo_estudio_previo = PreviousStudiesEntity()
        nuevo_estudio_previo.precedents = previous_studies.precedents
        nuevo_estudio_previo.justification = previous_studies.justification
        nuevo_estudio_previo.scope = previous_studies.scope
        nuevo_estudio_previo.overall_objective = previous_studies.overall_objective
        nuevo_estudio_previo.term = previous_studies.term
        nuevo_estudio_previo.obligations = previous_studies.obligations
        nuevo_estudio_previo.supervisor = previous_studies.supervisor
        nuevo_estudio_previo.contact_ei = previous_studies.contact_ei
        nuevo_estudio_previo.participants_ei = previous_studies.participants_ei
        nuevo_estudio_previo.user_session = usuario.id
        nuevo_estudio_previo.create_date = datetime.now().replace(tzinfo=None)
        nuevo_estudio_previo.total_value = previous_studies.total_value
        nuevo_estudio_previo.contributions_ei = previous_studies.contributions_ei
        nuevo_estudio_previo.total_value_executes_fpn = (
            previous_studies.total_value_executes_fpn
        )
        nuevo_estudio_previo.total_value_executes_ei = (
            previous_studies.total_value_executes_ei
        )
        nuevo_estudio_previo.previous_studies_states_id = (
            previous_studies.previous_studies_states_id
        )
        nuevo_estudio_previo.approval_request_id = previous_studies.approval_request_id
        nuevo_estudio_previo.implementer_id = previous_studies.implementer_id
        nuevo_estudio_previo.persons_id = previous_studies.persons_id
        nuevo_estudio_previo.capacity_assessment_id = (
            previous_studies.capacity_assessment_id
        )
        nuevo_estudio_previo.contributions_fpn = previous_studies.contributions_fpn
        nuevo_estudio_previo.estimated_term = previous_studies.estimated_term
        nuevo_estudio_previo.program_id = previous_studies.program_id
        nuevo_estudio_previo.code = f"EP-{fecha_actual.year}-{estudios_previos+1:02d}"
        #
        nuevo_estudio_previo.modality_id = previous_studies.modality_id
        nuevo_estudio_previo.agreement_type_id = previous_studies.agreement_type_id
        nuevo_estudio_previo.is_specifi_minute = previous_studies.is_specifi_minute
        nuevo_estudio_previo.framework_agreement_id = (
            previous_studies.framework_agreement_id
        )
        nuevo_estudio_previo.previous_studies_states_id = 1

        nuevo_estudio_previo.department = previous_studies.department
        nuevo_estudio_previo.municipality = previous_studies.municipality
        nuevo_estudio_previo.village = previous_studies.village
        nuevo_estudio_previo.have_aatis = previous_studies.have_aatis
        nuevo_estudio_previo.aatis = previous_studies.aatis
        nuevo_estudio_previo.councils = previous_studies.councils
        nuevo_estudio_previo.resguardo = previous_studies.resguardo
        nuevo_estudio_previo.region_id = previous_studies.region_id
        nuevo_estudio_previo.hectares = previous_studies.hectares
        nuevo_estudio_previo.beneficiaries = previous_studies.beneficiaries

        db.add(nuevo_estudio_previo)
        db.flush()

        for riesgo in previous_studies.riesgos or []:
            db.add(
                Risks(
                    risk=riesgo.risk,
                    mitigation=riesgo.mitigation,
                    previous_studies_id=nuevo_estudio_previo.id,
                )
            )

        EjecucionAportesService.guardar_seccion(
            nuevo_estudio_previo.id,
            previous_studies.aportes_fpn,
            previous_studies.aportes_ei,
            previous_studies.ejecucion_aportes,
            db,
            previous_studies.modality_id,
        )

        agreement = AgreementsCreateBase(
            precedents=previous_studies.precedents,
            justification=previous_studies.justification,
            scope=previous_studies.scope,
            value_executes_fpn=previous_studies.total_value_executes_fpn,
            value_executes_entity=previous_studies.total_value_executes_ei,
            description=previous_studies.overall_objective,
            time_limit=previous_studies.term,
            total_value=previous_studies.total_value,
            program_id=previous_studies.program_id,
            prevou_study_id=nuevo_estudio_previo.id,
            modality_id=nuevo_estudio_previo.modality_id,
            agreement_type_id=nuevo_estudio_previo.agreement_type_id,
            code=(
                nuevo_estudio_previo.capacity_assessment.code
                if nuevo_estudio_previo.capacity_assessment
                else None
            ),
            department=previous_studies.department,
            municipality=previous_studies.municipality,
            village=previous_studies.village,
            have_aatis=previous_studies.have_aatis,
            aatis=previous_studies.aatis,
            councils=previous_studies.councils,
            resguard=previous_studies.resguardo,
            region_id=previous_studies.region_id,
            hectares=previous_studies.hectares,
            beneficiaries=previous_studies.beneficiaries,
        )
        resultado_acuerdo = AgreementssService.crear_agreement(
            agreement, db, confirmar=False
        )

        preciosStudieUpted = CapacityAssessments.actualizar_estado(
            previous_studies.capacity_assessment_id, db, usuario_guid, confirmar=False
        )

        if (
            not preciosStudieUpted.solicitud_exitosa
            or preciosStudieUpted.identity is None
        ):
            raise ValueError(
                preciosStudieUpted.mensaje
                or "No se pudo actualizar el estado de la evaluacion de capacidades"
            )

        if (
            not resultado_acuerdo.solicitud_exitosa
            or resultado_acuerdo.identity is None
        ):
            raise ValueError(resultado_acuerdo.mensaje or "No se pudo crear el acuerdo")

        AgreementCoreService.guardar(
            nuevo_estudio_previo.id,
            resultado_acuerdo.identity,
            previous_studies.cores,
            db,
        )

        productos_nuevos = {}
        if previous_studies.objetivos:
            productos_nuevos = AgreementsProductsService.guardar_objetivos(
                resultado_acuerdo.identity, previous_studies.objetivos, db
            )
        if previous_studies.desembolsos:
            DisbursementsService.guardar_desembolsos(
                resultado_acuerdo.identity,
                previous_studies.desembolsos,
                productos_nuevos,
                db,
            )

        db.commit()
        db.refresh(nuevo_estudio_previo)

        if previous_studies.enviar_aprobacion:

            id_categoria_aprobacion = (
                SolicitudesAprobacionService.obtener_categoria_aprobacion(
                    CATEGORIA_APROBACION_previous_studies, db
                )
            )
            if not id_categoria_aprobacion:
                raise Exception(
                    f"No se encontró la categoría de aprobación con el código {CATEGORIA_APROBACION_previous_studies}"
                )

            usuario_lider_pilar = UsuariosRepository.obtener_por_person_id(
                nuevo_estudio_previo.capacity_assessment.pillar.person_id, db
            )

            id_solicitud_aprobacion = (
                SolicitudesAprobacionService.crear_solicitud_aprobacion(
                    id_categoria_aprobacion,
                    nuevo_estudio_previo.id,
                    usuario.id,
                    nuevo_estudio_previo.code,  # code
                    db,
                    usuario_lider_pilar.id if usuario_lider_pilar else None,
                    id_programa=nuevo_estudio_previo.program_id,
                )
            )
            nuevo_estudio_previo.previous_studies_states_id = 2
            nuevo_estudio_previo.approval_request_id = id_solicitud_aprobacion
            db.commit()
            db.refresh(nuevo_estudio_previo)

            # INICIO NOTIFICACION

            template_data = {
                "capacity_assessment": (
                    nuevo_estudio_previo.capacity_assessment.name
                    if nuevo_estudio_previo.capacity_assessment
                    else nuevo_estudio_previo.code
                ),
                "estado": "Enviado a aprobación",
                "persons": (
                    " ".join(
                        p
                        for p in [
                            nuevo_estudio_previo.persons.first_name,
                            nuevo_estudio_previo.persons.other_name,
                            nuevo_estudio_previo.persons.last_name,
                            nuevo_estudio_previo.persons.other_last_name,
                        ]
                        if p
                    )
                    if nuevo_estudio_previo.persons
                    else None
                ),
                "implementers": (
                    nuevo_estudio_previo.implementers.acronym
                    if nuevo_estudio_previo.implementers
                    else None
                ),
                "programs": (
                    nuevo_estudio_previo.programs.description
                    if nuevo_estudio_previo.programs
                    else None
                ),
                "precedents": nuevo_estudio_previo.precedents,
                "justification": nuevo_estudio_previo.justification,
                "scope": nuevo_estudio_previo.scope,
                "overall_objective": nuevo_estudio_previo.overall_objective,
                "obligations": nuevo_estudio_previo.obligations,
                "term": nuevo_estudio_previo.term,
                "estimated_term": nuevo_estudio_previo.estimated_term,
                "supervisor": nuevo_estudio_previo.supervisor,
                "contributions_fpn": nuevo_estudio_previo.contributions_fpn,
                "contributions_ei": nuevo_estudio_previo.contributions_ei,
                "total_value_executes_fpn": nuevo_estudio_previo.total_value_executes_fpn,
                "total_value_executes_ei": nuevo_estudio_previo.total_value_executes_ei,
                "total_value": nuevo_estudio_previo.total_value,
                "comentarios": "",
            }

            env = Environment(loader=FileSystemLoader(""))
            template = env.get_template("templates/notificacion_est_previos.html")
            html_out = template.render(**template_data)

            # Obtener destinatarios de correo
            destinatarios = []
            if nuevo_estudio_previo.persons_id:
                persona = (
                    db.query(Persons)
                    .filter(Persons.id == nuevo_estudio_previo.persons_id)
                    .first()
                )
                if persona and persona.email:
                    destinatarios.append(persona.email)

            if usuario.email and usuario.email not in destinatarios:
                destinatarios.append(usuario.email)

            to_recipients = [
                {"emailAddress": {"address": correo}} for correo in destinatarios
            ]

            if to_recipients:
                background_tasks.add_task(
                    NotificacionesService.solicitud_viaje,
                    f"Solicitud de estudio previo {nuevo_estudio_previo.code} enviada por aprobación",
                    to_recipients,
                    html_out,
                    "",
                    "",
                    db,
                )
        # FIN NOTIFICACION
        respuesta.identity = nuevo_estudio_previo.id
        respuesta.mensaje = "Estudio previo creado exitosamente"

        return respuesta

    except Exception as e:
        logging.error(f"Error al crear estudio previo: {e}")
        print("el error es:", e)
        db.rollback()
        return ResponseRequest(solicitud_exitosa=False, mensaje=str(e))


def obtener_por_guid(guid: str, db: Session) -> PreviousStudiesBase | None:
    e = PreviousStudiesRepository.obtener_por_guid(guid, db)
    if not e:
        return None
    agreetment = AgreementRepository.obtener_por_id_estudio_previo(e.id, db)
    return PreviousStudiesBase(
        id=int(e.id),
        precedents=e.precedents,
        justification=e.justification,
        scope=e.scope,
        overall_objective=e.overall_objective,
        term=e.term,
        obligations=e.obligations,
        supervisor=e.supervisor,
        contact_ei=e.contact_ei,
        participants_ei=e.participants_ei,
        user_session=e.user_session,
        create_date=e.create_date,
        total_value=e.total_value,
        contributions_ei=e.contributions_ei,
        total_value_executes_fpn=e.total_value_executes_fpn,
        total_value_executes_ei=e.total_value_executes_ei,
        contributions_fpn=e.contributions_fpn,
        estimated_term=e.estimated_term,
        previous_studies_states_id=e.previous_studies_states_id,
        prev_studies_state=e.prev_studies_state.state if e.prev_studies_state else None,
        approval_request_id=e.approval_request_id,
        guid=e.guid,
        app_request=e.app_request.name if e.app_request else None,
        implementer_id=e.implementer_id,
        implementers=(
            e.implementers.acronym
            if (e.implementers and hasattr(e.implementers, "acronym"))
            else None
        ),
        persons_id=e.persons_id,
        persons=(
            " ".join(
                p
                for p in [
                    e.persons.first_name,
                    e.persons.other_name,
                    e.persons.last_name,
                    e.persons.other_last_name,
                ]
                if p
            )
            if e.persons
            else None
        ),
        capacity_assessment_id=e.capacity_assessment_id,
        capacity_assessment=(
            e.capacity_assessment.name if e.capacity_assessment else None
        ),
        program_id=e.program_id,
        programs=e.programs.description if e.programs else None,
        codde=e.code,
        agreetment_id=agreetment.id if agreetment else None,
        modality_id=e.modality_id,
        modality=e.modality.name if e.modality else None,
        agreement_type_id=e.agreement_type_id,
        agreement_type=e.agreement_type.name if e.agreement_type else None,
        capacity_assessment_guid=(
            e.capacity_assessment.guid if e.capacity_assessment else None
        ),
        capacity_implementer_id=(
            getattr(e.capacity_assessment, "implementer_id", None) or e.implementer_id
        ),
        capacity_implementer_name=(
            e.capacity_assessment.implementer.acronym
            if getattr(e.capacity_assessment, "implementer", None)
            else e.implementers.acronym if e.implementers else None
        ),
        aportes_ei=AportesEiService.obtener(e.id, db),
        aportes_fpn=FuentesService.obtener_aportes(e.id, db),
        ejecucion_aportes=EjecucionAportesService.obtener(e.id, db),
        objetivos=(
            AgreementsProductsService.obtener_objetivos(agreetment.id, db)
            if agreetment
            else []
        ),
        desembolsos=(
            DisbursementsService.obtener_desembolsos(agreetment.id, db)
            if agreetment
            else []
        ),
        department=e.department,
        municipality=e.municipality,
        village=e.village,
        have_aatis=e.have_aatis,
        aatis=e.aatis,
        councils=e.councils,
        resguardo=e.resguardo,
        region_id=e.region_id,
        cores=AgreementCoreService.obtener(e.id, db),
        depto_id=_obtener_depto_id(e.region_id, db),
        framework_agreement_id=e.framework_agreement_id,
        hectares=e.hectares,
        beneficiaries=e.beneficiaries,
    )


def listar_previous_studies_por_usuario_sp(
    db: Session,
    usuario_guid: str,
    page: int,
    estado: list[int],
    filtro: str,
    programa: int,
) -> list[PreviousStudiesListDTO]:

    return PreviousStudiesRepository.listar_previous_studies_por_usuario_sp(
        usuario_guid, db, page, estado, filtro, programa
    )


def procesar_accion_solicitud_aprobacion(
    accion: AccionSolicitudAprobacion,
    usuario_guid: str,
    id_categoria: int,
    db: Session,
    background_tasks: BackgroundTasks,
) -> ResponseRequest:
    try:
        usuario = UsuariosRepository.obtener_por_guid_msft(usuario_guid.strip(), db)
        if not usuario:
            raise PruebaNotFoundError("Usuario no encontrado")

        respuesta = SolicitudesAprobacionService.actualizar_ruta(
            accion,
            id_categoria,
            usuario.id,
            db,
            id_supervisor=None,
            identity=accion.estudio_previo.id,
        )

        if respuesta.solicitud_exitosa:
            estudio_db = (
                PreviousStudiesRepository.obtener_por_guid_id_solicitud_aprobacion(
                    accion.estudio_previo.guid, accion.id_solicitud_aprobacion, db
                )
            )
            if not estudio_db:
                raise PruebaNotFoundError("Estudio previo no encontrado")

            if respuesta.mensaje == "RUTA_COMPLETA":
                estudio_db.previous_studies_states_id = ID_ESTADO_APROBADO
            elif respuesta.mensaje == "EN_PROCESO":
                estudio_db.previous_studies_states_id = ID_ESTADO_REVISION
            elif respuesta.mensaje == "AJUSTES":
                estudio_db.previous_studies_states_id = ID_ESTADO_AJUSTES

            db.commit()
            db.refresh(estudio_db)

            # INCIO notificacion

            nombres_estado = {
                ID_ESTADO_APROBADO: "Aprobado",
                ID_ESTADO_REVISION: "En revision",
                ID_ESTADO_AJUSTES: "Solicitud de ajustes",
            }
            estado_nombre = nombres_estado.get(
                estudio_db.previous_studies_states_id, ""
            )

            template_data = {
                "capacity_assessment": (
                    estudio_db.capacity_assessment.name
                    if estudio_db.capacity_assessment
                    else estudio_db.code
                ),
                "estado": estado_nombre,
                "persons": (
                    " ".join(
                        p
                        for p in [
                            estudio_db.persons.first_name,
                            estudio_db.persons.other_name,
                            estudio_db.persons.last_name,
                            estudio_db.persons.other_last_name,
                        ]
                        if p
                    )
                    if estudio_db.persons
                    else None
                ),
                "implementers": (
                    estudio_db.implementers.acronym if estudio_db.implementers else None
                ),
                "programs": (
                    estudio_db.programs.description if estudio_db.programs else None
                ),
                "precedents": estudio_db.precedents,
                "justification": estudio_db.justification,
                "scope": estudio_db.scope,
                "overall_objective": estudio_db.overall_objective,
                "obligations": estudio_db.obligations,
                "term": estudio_db.term,
                "estimated_term": estudio_db.estimated_term,
                "supervisor": estudio_db.supervisor,
                "contributions_fpn": estudio_db.contributions_fpn,
                "contributions_ei": estudio_db.contributions_ei,
                "total_value_executes_fpn": estudio_db.total_value_executes_fpn,
                "total_value_executes_ei": estudio_db.total_value_executes_ei,
                "total_value": estudio_db.total_value,
                "comentarios": getattr(accion, "comentarios", ""),
            }

            env = Environment(loader=FileSystemLoader(""))
            template = env.get_template("templates/notificacion_est_previos.html")
            html_out = template.render(**template_data)

            destinatarios = []
            if estudio_db.persons_id:
                persona = (
                    db.query(Persons)
                    .filter(Persons.id == estudio_db.persons_id)
                    .first()
                )
                if persona and persona.email:
                    destinatarios.append(persona.email)

            if usuario.email and usuario.email not in destinatarios:
                destinatarios.append(usuario.email)

            to_recipients = [
                {"emailAddress": {"address": correo}} for correo in destinatarios
            ]

            if to_recipients:
                background_tasks.add_task(
                    NotificacionesService.solicitud_viaje,
                    f"Estudio previo {estudio_db.code} - {estado_nombre}",
                    to_recipients,
                    html_out,
                    "",
                    "",
                    db,
                )

        # FIN  notificacion

        return respuesta
    except Exception as e:
        logging.error(f"Error al procesar acción de aprobación de estudio previo: {e}")
        return ResponseRequest(solicitud_exitosa=False, mensaje=str(e))


def obtener_por_guid_id_solicitud_aprobacion(
    guid: str, id_solicitud_aprobacion: int, db: Session
) -> PreviousStudiesEntity | None:
    try:
        return (
            db.query(PreviousStudiesEntity)
            .filter(
                PreviousStudiesEntity.guid == guid,
                PreviousStudiesEntity.approval_request_id == id_solicitud_aprobacion,
            )
            .first()
        )
    except Exception as e:
        logging.error(
            f"Failed to get PreviousStudies by guid and approval_request_id: {str(e)}"
        )
        raise PruebaNotFoundError(str(e))


def actualizar(
    id: int,
    payload: PreviousStudiesCreate,
    db: Session,
    usuario_guid: str,
    background_tasks: BackgroundTasks,
) -> ResponseRequest:
    try:
        usuario = UsuariosRepository.obtener_por_guid_msft(usuario_guid.strip(), db)
        if not usuario:
            raise PruebaNotFoundError("Usuario no encontrado")

        registro = PreviousStudiesRepository.obtener_por_id(id, db)
        if not registro:
            return ResponseRequest(
                solicitud_exitosa=False, mensaje="Estudio previo no encontrado"
            )

        registro.precedents = payload.precedents
        registro.justification = payload.justification
        registro.scope = payload.scope
        registro.overall_objective = payload.overall_objective
        registro.term = payload.term
        registro.obligations = payload.obligations
        registro.supervisor = payload.supervisor
        if "contact_ei" in payload.model_fields_set:
            registro.contact_ei = payload.contact_ei
        if "participants_ei" in payload.model_fields_set:
            registro.participants_ei = payload.participants_ei
        registro.total_value = payload.total_value
        registro.contributions_ei = payload.contributions_ei
        registro.total_value_executes_fpn = payload.total_value_executes_fpn
        registro.total_value_executes_ei = payload.total_value_executes_ei
        registro.previous_studies_states_id = payload.previous_studies_states_id
        if "implementer_id" in payload.model_fields_set:
            registro.implementer_id = payload.implementer_id
        registro.persons_id = payload.persons_id
        if "capacity_assessment_id" in payload.model_fields_set:
            registro.capacity_assessment_id = payload.capacity_assessment_id
        registro.contributions_fpn = payload.contributions_fpn
        registro.estimated_term = payload.estimated_term
        registro.program_id = payload.program_id
        registro.is_specifi_minute = payload.is_specifi_minute
        if "modality_id" in payload.model_fields_set:
            registro.modality_id = payload.modality_id
        if "agreement_type_id" in payload.model_fields_set:
            registro.agreement_type_id = payload.agreement_type_id
        if "modality_id" in payload.model_fields_set or "agreement_type_id" in payload.model_fields_set:
            acuerdo_clasificacion = AgreementRepository.obtener_por_id_estudio_previo(registro.id, db)
            if acuerdo_clasificacion:
                if "modality_id" in payload.model_fields_set:
                    acuerdo_clasificacion.modality_id = payload.modality_id
                if "agreement_type_id" in payload.model_fields_set:
                    acuerdo_clasificacion.agreement_type_id = payload.agreement_type_id
        registro.framework_agreement_id = payload.framework_agreement_id
        registro.department = payload.department
        registro.municipality = payload.municipality
        registro.village = payload.village
        registro.have_aatis = payload.have_aatis
        registro.aatis = payload.aatis
        registro.councils = payload.councils
        registro.resguardo = payload.resguardo
        registro.region_id = payload.region_id
        registro.hectares = payload.hectares
        registro.beneficiaries = payload.beneficiaries

        if payload.cores is not None:
            acuerdo_cores = AgreementRepository.obtener_por_id_estudio_previo(
                registro.id, db
            )
            if not acuerdo_cores:
                raise ValueError("El estudio previo no tiene un acuerdo asociado")
            AgreementCoreService.guardar(
                registro.id, acuerdo_cores.id, payload.cores, db
            )

        if payload.objetivos or payload.desembolsos:
            acuerdo = AgreementRepository.obtener_por_id_estudio_previo(registro.id, db)
            if not acuerdo:
                raise ValueError(
                    "El estudio previo no tiene un acuerdo asociado para guardar los productos"
                )
            productos_nuevos = {}
            if payload.objetivos:
                productos_nuevos = AgreementsProductsService.guardar_objetivos(
                    acuerdo.id, payload.objetivos, db
                )
            if payload.desembolsos:
                DisbursementsService.guardar_desembolsos(
                    acuerdo.id, payload.desembolsos, productos_nuevos, db
                )

        EjecucionAportesService.guardar_seccion(
            registro.id,
            payload.aportes_fpn,
            payload.aportes_ei,
            payload.ejecucion_aportes,
            db,
            payload.modality_id,
        )

        db.commit()
        db.refresh(registro)

        if payload.enviar_aprobacion:
            id_categoria_aprobacion = (
                SolicitudesAprobacionService.obtener_categoria_aprobacion(
                    CATEGORIA_APROBACION_previous_studies, db
                )
            )
            if not id_categoria_aprobacion:
                raise Exception(
                    f"No se encontró la categoría de aprobación con el código {CATEGORIA_APROBACION_previous_studies}"
                )

            id_solicitud_aprobacion = (
                SolicitudesAprobacionService.crear_solicitud_aprobacion(
                    id_categoria_aprobacion,
                    registro.id,
                    usuario.id,
                    registro.code,
                    db,
                    id_programa=registro.program_id,
                )
            )

            registro.approval_request_id = id_solicitud_aprobacion
            db.commit()
            db.refresh(registro)

            # INICIO NOTIFICACION

            template_data = {
                "capacity_assessment": (
                    registro.capacity_assessment.name
                    if registro.capacity_assessment
                    else registro.code
                ),
                "estado": "Enviado a aprobación",
                "persons": (
                    " ".join(
                        p
                        for p in [
                            registro.persons.first_name,
                            registro.persons.other_name,
                            registro.persons.last_name,
                            registro.persons.other_last_name,
                        ]
                        if p
                    )
                    if registro.persons
                    else None
                ),
                "implementers": (
                    registro.implementers.acronym if registro.implementers else None
                ),
                "programs": (
                    registro.programs.description if registro.programs else None
                ),
                "precedents": registro.precedents,
                "justification": registro.justification,
                "scope": registro.scope,
                "overall_objective": registro.overall_objective,
                "obligations": registro.obligations,
                "term": registro.term,
                "estimated_term": registro.estimated_term,
                "supervisor": registro.supervisor,
                "contributions_fpn": registro.contributions_fpn,
                "contributions_ei": registro.contributions_ei,
                "total_value_executes_fpn": registro.total_value_executes_fpn,
                "total_value_executes_ei": registro.total_value_executes_ei,
                "total_value": registro.total_value,
                "comentarios": "",
            }

            env = Environment(loader=FileSystemLoader(""))
            template = env.get_template("templates/notificacion_est_previos.html")
            html_out = template.render(**template_data)

            destinatarios = []
            if registro.persons_id:
                persona = (
                    db.query(Persons).filter(Persons.id == registro.persons_id).first()
                )
                if persona and persona.email:
                    destinatarios.append(persona.email)

            if usuario.email and usuario.email not in destinatarios:
                destinatarios.append(usuario.email)

            to_recipients = [
                {"emailAddress": {"address": correo}} for correo in destinatarios
            ]

            if to_recipients:
                background_tasks.add_task(
                    NotificacionesService.solicitud_viaje,
                    f"Estudio previo {registro.code} enviado por aprobación",
                    to_recipients,
                    html_out,
                    "",
                    "",
                    db,
                )

            # FIN NOTIFICACION

        return ResponseRequest(
            solicitud_exitosa=True,
            mensaje="Estudio previo actualizado exitosamente",
            identity=registro.id,
        )
    except Exception as e:
        db.rollback()
        logging.error(f"Error al actualizar estudio previo: {e}")
        return ResponseRequest(solicitud_exitosa=False, mensaje=str(e))


def obtener_formato_ep(guid: str, db: Session, tipo: str = "ep"):
    try:
        estudios_previos = PreviousStudiesRepository.obtener_por_guid(guid, db)
        if not estudios_previos:
            raise PruebaNotFoundError("Estudio previo no encontrado")
        evaluacion_capacidades = (
            estudios_previos.capacity_assessment if estudios_previos else None
        )
        agreetment = (
            AgreementRepository.obtener_por_id_estudio_previo(estudios_previos.id, db)
            if estudios_previos
            else None
        )
        obtejivos_actividades_productos = ""
        desembolsos = []
        aportes_fpn = FuentesService.obtener_aportes(estudios_previos.id, db)
        aportes_ei = AportesEiService.obtener(estudios_previos.id, db)
        total_aportes_fpn = sum(aporte.complementary_value for aporte in aportes_fpn)
        total_aportes_ei = sum(aporte.complementary_value for aporte in aportes_ei)
        valor_total = total_aportes_fpn + total_aportes_ei
        pilar = evaluacion_capacidades.pillar if evaluacion_capacidades else None
        lider = pilar.person if pilar else None
        pid = evaluacion_capacidades.pid if evaluacion_capacidades else None
        if agreetment:
            productos = (
                AgreementsProductsRepository.obtener_por_id_agreement(agreetment.id, db)
                if agreetment
                else []
            )
            obtejivos_actividades_productos = construir_objetivos_actividades_productos(
                productos
            )
            desembolsos = (
                AgreementsProductsRepository.obtener_desembolsos_por_id_agreement(
                    agreetment.id, db
                )
            )
        diccionario = {
            "<<DESEMBOLSOS>>": desembolsos,
            "<<RIESGOS>>": estudios_previos.risks or [],
            "<<TABLA_APORTES_FPN>>": aportes_fpn,
            "<<OBJETIVOS_ACTIVIDADES_PRODUCTOS>>": obtejivos_actividades_productos,
            "<<ANTECEDENTES>>": estudios_previos.precedents,
            "<<JUSTIFICACION>>": estudios_previos.justification,
            "<<ALCANCE>>": estudios_previos.scope,
            "<<OBJETIVO_GENERAL>>": estudios_previos.overall_objective,
            "<<PLAZO_NUM>>": estudios_previos.term,
            "<<PLAZO_LETRAS>>": num2words(estudios_previos.term, lang="es_CO"),
            "<<OBLIGACIONES>>": estudios_previos.obligations,
            "<<FUNCIONES_SUPERVISOR>>": estudios_previos.supervisor,
            "<<VALOR_TOTAL>>": f"{valor_total:,.2f}".replace(",", "#")
            .replace(".", ",")
            .replace("#", "."),
            "<<VALOR_TOTAL_LETRAS>>": num2words(
                valor_total, lang="es_CO"
            ),
            "<<APORTE_FPN>>": f"{total_aportes_fpn:,.2f}".replace(
                ",", "#"
            )
            .replace(".", ",")
            .replace("#", "."),
            "<<APORTE_FPN_LETRAS>>": num2words(
                total_aportes_fpn, lang="es_CO"
            ),
            "<<APORTES_EI>>": f"{total_aportes_ei:,.2f}".replace(
                ",", "#"
            )
            .replace(".", ",")
            .replace("#", "."),
            "<<APORTES_EI_LETRAS>>": num2words(
                total_aportes_ei, lang="es_CO"
            ),
            "<<CONTACTO_EI>>": estudios_previos.contact_ei,
            "<<INTEGRANTES_EI>>": estudios_previos.participants_ei,
            "<<VALOR_EJECUTA_EI>>": f"{estudios_previos.total_value_executes_ei:,.2f}".replace(
                ",", "#"
            )
            .replace(".", ",")
            .replace("#", "."),
            "<<VALOR_EJECUTA_EI_LETRAS>>": num2words(
                estudios_previos.total_value_executes_ei, lang="es_CO"
            ),
            "<<VALOR_EJECUTA_FPN>>": f"{estudios_previos.total_value_executes_fpn:,.2f}".replace(
                ",", "#"
            )
            .replace(".", ",")
            .replace("#", "."),
            "<<VALOR_EJECUTA_FPN_LETRAS>>": num2words(
                estudios_previos.total_value_executes_fpn, lang="es_CO"
            ),
            "<<NOMBRE_EI>>": (
                estudios_previos.implementers.name
                if estudios_previos.implementers
                else ""
            ),
            "<<ACRONIMO_EI>>": (
                estudios_previos.implementers.acronym
                if estudios_previos.implementers
                else ""
            ),
            "<<PILLAR>>": (
                evaluacion_capacidades.pillar_id
                if evaluacion_capacidades and evaluacion_capacidades.pillar_id
                else ""
            ),
            "<<PILLAR_DESCRIPTION>>": (pilar.description or "") if pilar else "",
            "<<PILLAR_LEADER>>": (
                " ".join(
                    p
                    for p in [
                        lider.first_name,
                        lider.other_name,
                        lider.last_name,
                        lider.other_last_name,
                    ]
                    if p
                )
                if lider
                else ""
            ),
            "<<PILLAR_LEADER_EMAIL>>": (lider.email or "") if lider else "",
            "<<EI_CONTACTO_REP_LEGAL>>": (
                estudios_previos.contact_ei if estudios_previos.contact_ei else ""
            ),
            "<<EI_INTEGRANTES>>": (
                estudios_previos.participants_ei
                if estudios_previos.participants_ei
                else ""
            ),
            "<<PID>>": (pid.name or "") if pid else "",
            # "<< ACTIVIDAD >>":(),
            #  "<< RUBRO_CORTO >>":(),
            #  "<<DETALLE_CONTRAPARTIDA>>":(),
        }

        if tipo == "ep":
            return generar_formato_ep(diccionario, estudios_previos)
        return generar_formato_ep(diccionario, estudios_previos, tipo)

    except PruebaNotFoundError:
        raise
    except Exception as e:
        logging.error(f"Error al obtener formato EP por guid: {str(e)}")
        raise
