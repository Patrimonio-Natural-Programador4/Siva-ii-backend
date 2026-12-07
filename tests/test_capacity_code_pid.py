import os
from types import SimpleNamespace
from unittest.mock import patch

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
