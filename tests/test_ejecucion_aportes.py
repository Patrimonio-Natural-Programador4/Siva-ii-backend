import os
import unittest
from types import SimpleNamespace
from unittest.mock import PropertyMock, patch
from uuid import uuid4

os.environ.setdefault("DATABASE_URL", "sqlite://")

import test_aportes_ei as ei_tests
from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from controllers.PreviousStudiesController import router
from database.database import get_db
from dependencies.auth_dependency import get_current_user_oid
from dto.AportesEiDTO import AporteEiCreate
from dto.EjecucionAportesDTO import EjecucionAporte, ValorEjecucion
from dto.FuentesDTO import AporteFpnCreate
from dto.PreviousStudiesDTO import PreviousStudiesCreate
from dto.ResponseRequest import ResponseRequest
from entity.acquisitions import Acquisitions
from entity.agreement_implementer_execution import AgreementImplementerExecution
from entity.implementers import Implementers
from entity.padstatus import PadStatus
from entity.previous_studies import PreviousStudies
from services import EjecucionAportesService as execution
from services import FuentesService, PreviousStudiesService as studies


class EjecucionAportesTests(unittest.TestCase):
    def setUp(self):
        ei_tests.AportesEiTests.setUp(self)
        ei_tests.AportesEiTests.crear_tabla_estudios(self)
        self.guid = uuid4()
        self.db.add(PreviousStudies(id=7, guid=self.guid, implementer_id=1))
        self.db.add(Implementers(id=96, name="FPN", acronym="FPN", identification_type=1))
        self.db.add(PadStatus(id=9, name="Pendiente por Contratar"))
        for id_adquisicion in (11, 12):
            self.db.add(Acquisitions(
                id=id_adquisicion, process_number=id_adquisicion, type="Bien",
                pid_id=3, activity_id=4, person_id_implementer=96, status_id=9,
                appropriate_pending=1000, purchase_type_id=1, expense_category_id=1,
            ))
        self.db.commit()
        self.fpn = [
            AporteFpnCreate(adquisition_id=11, pid_id=3, activity_id=4, complementary_value=100),
            AporteFpnCreate(adquisition_id=12, pid_id=3, activity_id=4, complementary_value=200),
        ]
        self.ei = [AporteEiCreate(implementer_id=1, complementary_value=50),
                   AporteEiCreate(implementer_id=2, complementary_value=50)]
        self.filas = [
            EjecucionAporte(adquisition_id=11, valores=[
                ValorEjecucion(implementer_id=96, value=40), ValorEjecucion(implementer_id=1, value=60),
            ]),
            EjecucionAporte(adquisition_id=12, valores=[
                ValorEjecucion(implementer_id=96, value=0), ValorEjecucion(implementer_id=1, value=200),
            ]),
        ]

    def guardar(self):
        execution.guardar_seccion(7, self.fpn, self.ei, self.filas, self.db)
        self.db.commit()

    def test_persistencia_distingue_fuentes_con_mismo_pid_y_actividad_y_conserva_ids(self):
        self.guardar()
        fuentes = FuentesService.obtener_aportes(7, self.db)
        ids = {fuente.adquisition_id: fuente.id for fuente in fuentes}
        registros = self.db.query(AgreementImplementerExecution).all()
        self.assertEqual(len(registros), 4)
        self.assertEqual({registro.id_agreement_implementer for registro in registros}, set(ids.values()))
        self.assertTrue(all(registro.id_agreetment is None and registro.id_previous_studies == 7 for registro in registros))
        self.assertEqual(execution.obtener(7, self.db), self.filas)
        self.fpn[0].complementary_value = 120
        self.filas[0].valores[0].value = 60
        self.guardar()
        self.assertEqual({fuente.adquisition_id: fuente.id for fuente in FuentesService.obtener_aportes(7, self.db)}, ids)
        self.assertEqual(execution.obtener(7, self.db)[0].valores[0].value, 60)

    def test_rechaza_totales_por_fila_y_entidades_ajenas_o_duplicadas(self):
        self.guardar()
        invalidas = [
            self.filas[:1],
            [self.filas[0], self.filas[0]],
            [EjecucionAporte(adquisition_id=11, valores=[ValorEjecucion(implementer_id=96, value=99)]), self.filas[1]],
            [EjecucionAporte(adquisition_id=11, valores=[ValorEjecucion(implementer_id=999, value=100)]), self.filas[1]],
            [EjecucionAporte(adquisition_id=11, valores=[
                ValorEjecucion(implementer_id=96, value=50), ValorEjecucion(implementer_id=96, value=50),
            ]), self.filas[1]],
        ]
        for filas in invalidas:
            with self.subTest(filas=filas), self.assertRaises(ValueError):
                execution.guardar_seccion(7, self.fpn, self.ei, filas, self.db)
            self.assertEqual(execution.obtener(7, self.db), self.filas)
        for value in (-1, 0.1, 9007199254740992):
            with self.assertRaises(ValidationError):
                ValorEjecucion(implementer_id=96, value=value)

    def test_modalidades_automaticas_se_calculan_y_rechazan_valores_manuales(self):
        for modalidad, valores in ((1, [0, 100]), (2, [100, 0])):
            automaticas = execution.automatica(self.fpn, 1, modalidad)
            self.assertEqual([v.value for v in automaticas[0].valores], valores)
            execution.validar(automaticas, self.fpn, 1, modalidad)
            with self.assertRaises(ValueError):
                execution.validar(self.filas, self.fpn, 1, modalidad)
            execution.guardar_seccion(7, self.fpn, self.ei, self.filas, self.db, modalidad)
            self.assertEqual(execution.obtener(7, self.db), automaticas)
            self.db.commit()
        execution.validar(self.filas, self.fpn, 1, 3)

    def test_cambiar_fuentes_sin_revisar_ejecucion_falla_y_limpieza_no_toca_otro_estudio(self):
        self.guardar()
        with self.assertRaises(ValueError):
            execution.guardar_seccion(7, self.fpn[:1], None, None, self.db)
        with self.assertRaises(ValueError):
            execution.guardar_seccion(7, None, self.ei[:1], [
                self.filas[0], EjecucionAporte(adquisition_id=12, valores=[ValorEjecucion(implementer_id=2, value=200)]),
            ], self.db)
        self.db.add(AgreementImplementerExecution(
            id_previous_studies=8, id_implementer=96, value=99,
        ))
        self.db.commit()
        execution.guardar_seccion(7, [], [], [], self.db)
        self.db.commit()
        self.assertEqual(FuentesService.obtener_aportes(7, self.db), [])
        self.assertEqual(execution.obtener(7, self.db), [])
        self.assertEqual(self.db.query(AgreementImplementerExecution).one().id_previous_studies, 8)

    def test_api_edita_recupera_y_revierte_todo_si_adquisicion_es_invalida(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[get_current_user_oid] = lambda: "usuario"
        with patch.object(studies.UsuariosRepository, "obtener_por_guid_msft", return_value=SimpleNamespace(id=3)), \
                patch.object(studies.PreviousStudiesRepository, "obtener_por_guid",
                             side_effect=lambda guid, db: db.get(PreviousStudies, 7)), \
                patch.object(studies.AgreementRepository, "obtener_por_id_estudio_previo", return_value=None), \
                patch.object(studies.AgreementCoreService, "obtener", return_value=[]), \
                TestClient(app) as client:
            payload = {
                "implementer_id": 1,
                "aportes_fpn": [aporte.model_dump() for aporte in self.fpn],
                "aportes_ei": [aporte.model_dump() for aporte in self.ei],
                "ejecucion_aportes": [fila.model_dump() for fila in self.filas],
            }
            response = client.put(f"/estudios-previos/{self.guid}", json=payload)
            self.assertTrue(response.json()["solicitud_exitosa"], response.text)
            detalle = client.get(f"/estudios-previos/{self.guid}/detalle")
            self.assertEqual(detalle.status_code, 200, detalle.text)
            self.assertEqual(len(detalle.json()["aportes_fpn"]), 2)
            self.assertEqual(detalle.json()["capacity_implementer_id"], 1)
            self.assertEqual(detalle.json()["capacity_implementer_name"], "EA")
            self.assertEqual(detalle.json()["ejecucion_aportes"], payload["ejecucion_aportes"])
            payload["aportes_fpn"][1]["pid_id"] = 999
            payload["precedents"] = "No debe persistir"
            response = client.put(f"/estudios-previos/{self.guid}", json=payload)
            self.assertFalse(response.json()["solicitud_exitosa"], response.text)
            self.db.expire_all()
            self.assertIsNone(self.db.get(PreviousStudies, 7).precedents)
            self.assertEqual(FuentesService.obtener_aportes(7, self.db)[1].pid_id, 3)
            self.assertEqual(execution.obtener(7, self.db), self.filas)
            response = client.put(f"/estudios-previos/{self.guid}", json={})
            self.assertTrue(response.json()["solicitud_exitosa"], response.text)
            self.assertEqual(execution.obtener(7, self.db), self.filas)

    def test_creacion_estudio_guarda_ejecucion_con_referencia_generada(self):
        usuario = SimpleNamespace(id=3, email=None)
        capacidad = SimpleNamespace(name="Evaluacion", code="EC-1", pillar=SimpleNamespace(person_id=3))
        with patch.object(studies.UsuariosRepository, "obtener_por_guid_msft", return_value=usuario), \
                patch.object(studies.UsuariosRepository, "obtener_por_person_id", return_value=usuario), \
                patch.object(studies.PreviousStudiesRepository, "numero_estudios_previos", return_value=1), \
                patch.object(PreviousStudies, "capacity_assessment", new_callable=PropertyMock, return_value=capacidad), \
                patch.object(studies.AgreementssService, "crear_agreement",
                             return_value=ResponseRequest(solicitud_exitosa=True, identity=8)), \
                patch.object(studies.CapacityAssessments, "actualizar_estado",
                             return_value=ResponseRequest(solicitud_exitosa=True, identity=1)), \
                patch.object(studies.SolicitudesAprobacionService, "obtener_categoria_aprobacion", return_value=1), \
                patch.object(studies.SolicitudesAprobacionService, "crear_solicitud_aprobacion", return_value=5):
            response = studies.crearEstudioPrevio(PreviousStudiesCreate(implementer_id=1,
                aportes_fpn=self.fpn, aportes_ei=self.ei, ejecucion_aportes=self.filas,
            ), self.db, "usuario", BackgroundTasks())
            self.assertTrue(response.solicitud_exitosa, response.mensaje)
            self.assertNotEqual(response.identity, 7)
            self.assertEqual(execution.obtener(response.identity, self.db), self.filas)
