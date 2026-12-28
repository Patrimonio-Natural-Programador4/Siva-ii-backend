from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse

from database.database import DbSession
from dependencies.auth_dependency import get_current_user_oid
from dto.AccionesSolicitudAprobacionDTO import AccionSolicitudAprobacion
from dto.PadApprovalDTO import (
    CatalogosOut,
    PadApprovalBase,
    PadApprovalCreate,
    PadApprovalListDTO,
)
from dto.PadModificationsLinesDTO import AsignarRubroItem, LineaCreadaOut
from services import PadApprovalService

router = APIRouter(prefix="/modificaciones-pad", tags=["Modificación PAD"])


def _respuesta(r):
    """Misma forma de respuesta que Estudios Previos para las acciones del flujo."""
    return JSONResponse(
        content=r.model_dump(),
        status_code=(
            status.HTTP_200_OK if r.solicitud_exitosa else status.HTTP_400_BAD_REQUEST
        ),
    )


@router.get("", response_model=list[PadApprovalListDTO])
def listar(
    db: DbSession,
    user_oid: str = Depends(get_current_user_oid),
    search: str | None = None,
    state_id: int | None = None,
    program_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
):
    return PadApprovalService.listar(search, state_id, program_id, page, page_size, db)


@router.get("/catalogos", response_model=CatalogosOut)
def catalogos(db: DbSession, user_oid: str = Depends(get_current_user_oid)):
    return PadApprovalService.catalogos(db)


@router.get("/{guid:uuid}", response_model=PadApprovalBase)
def obtener(guid: UUID, db: DbSession, user_oid: str = Depends(get_current_user_oid)):
    return PadApprovalService.obtener_por_guid(guid, db)


@router.post("", response_model=PadApprovalBase, status_code=status.HTTP_201_CREATED)
def crear(
    payload: PadApprovalCreate,
    db: DbSession,
    user_oid: str = Depends(get_current_user_oid),
):
    return PadApprovalService.crear(payload, user_oid, db)


@router.put("/{guid:uuid}", response_model=PadApprovalBase)
def actualizar(
    guid: UUID,
    payload: PadApprovalCreate,
    db: DbSession,
    user_oid: str = Depends(get_current_user_oid),
):
    return PadApprovalService.actualizar(guid, payload, db)


@router.post("/{guid:uuid}/anular", response_model=PadApprovalBase)
def anular(guid: UUID, db: DbSession, user_oid: str = Depends(get_current_user_oid)):
    return PadApprovalService.anular(guid, db)


@router.post("/{guid:uuid}/enviar", response_model=PadApprovalBase)
def enviar(guid: UUID, db: DbSession, user_oid: str = Depends(get_current_user_oid)):
    return PadApprovalService.enviar(guid, user_oid, db)


@router.get("/{guid:uuid}/validar_acciones_aprobacion")
def validar_acciones(
    guid: UUID, db: DbSession, user_oid: str = Depends(get_current_user_oid)
):
    r = PadApprovalService.validar_acciones(guid, user_oid, db)
    return JSONResponse(content=r.model_dump(), status_code=status.HTTP_200_OK)


@router.post("/{guid:uuid}/accion_solicitud_aprobacion")
def accion_solicitud_aprobacion(
    guid: UUID,
    accion: AccionSolicitudAprobacion,
    db: DbSession,
    user_oid: str = Depends(get_current_user_oid),
):
    return _respuesta(PadApprovalService.procesar_accion(guid, accion, user_oid, db))


@router.get("/{guid:uuid}/lineas-creadas", response_model=list[LineaCreadaOut])
def lineas_creadas(
    guid: UUID, db: DbSession, user_oid: str = Depends(get_current_user_oid)
):
    return PadApprovalService.lineas_creadas(guid, db)


@router.post("/{guid:uuid}/rubros", response_model=PadApprovalBase)
def asignar_rubros(
    guid: UUID,
    items: list[AsignarRubroItem],
    db: DbSession,
    user_oid: str = Depends(get_current_user_oid),
):
    # TODO: validar rol Presupuesto (Gestor Presupuesto / Administrador) con tu control_access
    return PadApprovalService.asignar_rubros(guid, items, db)
