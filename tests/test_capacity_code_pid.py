import os
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

os.environ.setdefault("DATABASE_URL", "sqlite://")

import api
from controllers.CapacityAssessmentsController import router
from database.database import get_db
from dependencies.auth_dependency import get_current_user_oid
from dto.CapacityAssessmentsDTO import CapacityAssessmentsCreate
from repository import CapacityAssessments as repository
from services import CapacityAssessments as service


def test_codigo_consulta_suffix_numerico_y_contador_vacio():
    class Session:
        def execute(self, query):
            sql = str(query)
            assert "'-([0-9]+)$'" in sql
            assert "COALESCE" in sql
            return SimpleNamespace(first=lambda: SimpleNamespace(max_consecutivo=0))

    resultado = repository.codigo_numero_mayor(Session())
    with patch.object(service.CapacityAssessments, "codigo_numero_mayor", return_value=resultado):
        response = service.codigo_numero_mayor(None)
    assert response.solicitud_exitosa
    assert response.identity == 0


def test_codigo_error_no_devuelve_exito_http():
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_current_user_oid] = lambda: "usuario"
    with patch.object(service.CapacityAssessments, "codigo_numero_mayor", side_effect=RuntimeError("error interno")), TestClient(app) as client:
        response = client.get("/evaluaciones-de-capacidades/codigo_numero_mayor")
    assert response.status_code == 500
    assert response.json()["detail"] == "No fue posible obtener el consecutivo de evaluación"


def test_pid_opcional_no_acepta_cero():
    assert CapacityAssessmentsCreate().pid_id is None
    assert CapacityAssessmentsCreate(pid_id=10).pid_id == 10
    with pytest.raises(ValidationError):
        CapacityAssessmentsCreate(pid_id=0)


def test_revisores_inicio_utiliza_flujo_y_usuarios_del_segundo_rol():
    usuario = SimpleNamespace(id=1)
    revisor = SimpleNamespace(id=7, first_name="Ana", other_name=None, last_name="López", other_last_name=None, email="a@example.test")
    db = SimpleNamespace(query=lambda *_: SimpleNamespace(filter=lambda *_: SimpleNamespace(first=lambda: SimpleNamespace(assign_reviewer=True))))
    with patch.object(service.UsuariosRepository, "obtener_por_guid_msft", return_value=usuario), \
         patch.object(service.SolicitudesAprobacionService, "obtener_categoria_aprobacion", return_value=3), \
         patch.object(service.FlujosAprobacionService, "obtener_flujo_aprobacion_x_categoria_x_usuario_inicio_flujo", return_value=(8, None, 1, 10, None, None, None)) as flujo, \
         patch.object(service.FlujosAprobacionService, "obtener_siguiente_paso_ruta", return_value=(2, 11, False, None, None, None)), \
         patch.object(service.ApprovalRequestHistoryRepository, "listar_usuarios_activos_rol", return_value=[revisor]):
        resultado = service.obtener_revisores_inicio(2, 4, "guid", db)
    flujo.assert_called_once_with(3, 1, db, 2, "PIVA")
    assert resultado["paso_id"] == 11
    assert resultado["usuarios"][0]["user_id"] == 7


def test_revisor_se_valida_y_no_se_usa_en_borrador():
    payload = CapacityAssessmentsCreate(program_id=2, pillar_id=4, reviewer_user_id=7, enviar_aprobacion=True)
    with patch.object(service, "obtener_revisores_inicio", return_value={"asigna_revisor": True, "paso_id": 11, "usuarios": [{"user_id": 7}]}):
        assert service.validar_revisor_inicio(payload, "guid", None) == 11
        payload.reviewer_user_id = 8
        with pytest.raises(ValueError):
            service.validar_revisor_inicio(payload, "guid", None)
        payload.enviar_aprobacion = False
        assert service.validar_revisor_inicio(payload, "guid", None) is None


def test_revisor_no_se_admite_si_paso_inicial_no_asigna():
    payload = CapacityAssessmentsCreate(program_id=2, pillar_id=1, reviewer_user_id=7, enviar_aprobacion=True)
    with patch.object(service, "obtener_revisores_inicio", return_value={"asigna_revisor": False, "usuarios": []}):
        with pytest.raises(ValueError):
            service.validar_revisor_inicio(payload, "guid", None)


def test_actualizar_estado_puede_participar_en_transaccion_del_estudio():
    db = MagicMock()
    registro = SimpleNamespace(id=5, capacity_assessments_states_id=1)
    db.query.return_value.filter.return_value.first.return_value = registro
    with patch.object(service.UsuariosRepository, "obtener_por_guid_msft", return_value=SimpleNamespace(id=1)):
        resultado = service.actualizar_estado(5, db, "guid", confirmar=False)
    assert resultado.solicitud_exitosa
    assert registro.capacity_assessments_states_id == 10
    db.flush.assert_called_once()
    db.commit.assert_not_called()


def test_flujo_sin_flag_no_consulta_usuarios_del_siguiente_rol():
    db = SimpleNamespace(query=lambda *_: SimpleNamespace(filter=lambda *_: SimpleNamespace(first=lambda: SimpleNamespace(assign_reviewer=False))))
    with patch.object(service.UsuariosRepository, "obtener_por_guid_msft", return_value=SimpleNamespace(id=1)), \
         patch.object(service.SolicitudesAprobacionService, "obtener_categoria_aprobacion", return_value=3), \
         patch.object(service.FlujosAprobacionService, "obtener_flujo_aprobacion_x_categoria_x_usuario_inicio_flujo", return_value=(8, None, 1, 10, None, None, None)), \
         patch.object(service.FlujosAprobacionService, "obtener_siguiente_paso_ruta") as siguiente:
        assert service.obtener_revisores_inicio(2, 1, "guid", db) == {"asigna_revisor": False, "usuarios": []}
    siguiente.assert_not_called()


@pytest.mark.parametrize("paralelo", [False, True])
def test_solicitud_asigna_revisor_unicamente_al_paso_elegido(paralelo):
    solicitudes = service.SolicitudesAprobacionService
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = SimpleNamespace(assign_reviewer=True)
    db.refresh.side_effect = lambda solicitud: setattr(solicitud, "approval_request_id", 99)
    flujo = (8, "evaluación", 1, 10, None, None, None)
    siguiente = (2, 11, False, None, None, "Pendiente")
    otro = (3, 12, False, None, None, "Pendiente")
    with patch.object(solicitudes.SolicitudesAprobacionRepository, "numero_solicitudes", return_value=0), \
         patch.object(solicitudes.FlujosAprobacionService, "obtener_flujo_aprobacion_x_categoria_x_usuario_inicio_flujo", return_value=flujo), \
         patch.object(solicitudes.FlujosAprobacionService, "obtener_siguiente_paso_ruta", return_value=siguiente), \
         patch.object(solicitudes.FlujosAprobacionService, "obtener_siguientes_pasos_ruta", return_value=[siguiente, otro]), \
         patch.object(solicitudes.ApprovalFlowRepository, "obtener_flujo", return_value=SimpleNamespace(is_parallel_approval=paralelo)), \
         patch.object(solicitudes.ApprovalRequestHistoryRepository, "usuario_asignable_rol", return_value=True), \
         patch.object(solicitudes, "asignar_inicio_ruta"), \
         patch.object(solicitudes, "asignar_siguiente_paso") as asignar:
        solicitudes.crear_solicitud_aprobacion(3, 4, 1, "EC", db, id_revisor=7, id_paso_revisor=11)
    assert asignar.call_args_list[0].args[4] == 7
    if paralelo:
        assert asignar.call_args_list[1].args[4] is None
