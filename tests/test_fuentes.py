import os
import unittest
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import MagicMock, patch

os.environ.setdefault("DATABASE_URL", "sqlite://")

import api
from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine, select
from sqlalchemy.dialects.postgresql import CITEXT
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from controllers.PreviousStudiesController import router
from database.database import get_db
from dependencies.auth_dependency import get_current_user_oid
from dto.FuentesDTO import AporteFpnCreate
from dto.PreviousStudiesDTO import PreviousStudiesBase, PreviousStudiesCreate
from dto.ResponseRequest import ResponseRequest
from entity.acquisitions import Acquisitions
from entity.activities import Activities
from entity.agreement_implementer import AgreementImplementer
from entity.padstatus import PadStatus
from entity.Pidss import Pids
from entity.pillars import Pillars
from repository.ActivitiesRepository import Activities_list
from services import FuentesService
from services import PreviousStudiesService as studies


class FuentesTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        metadata = MetaData()
        for model in (Acquisitions, Activities, AgreementImplementer, PadStatus, Pids, Pillars):
            Table(model.__tablename__, metadata, *[
                Column(col.name, Integer() if col.primary_key else String() if isinstance(col.type, CITEXT) else col.type,
                       primary_key=col.primary_key)
                for col in model.__table__.columns
            ])
        metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        for id, parent in ((1, None), (2, 1), (3, 2), (4, 3), (5, 4), (6, None)):
            self.db.execute(metadata.tables["activities"].insert().values(
                id=id, activity_id=parent, code=str(id), description=f"Actividad {id}", pillar_id=1,
            ))
        self.db.execute(metadata.tables["pids"].insert().values(id=1, name="PID prueba"))
        self.db.execute(metadata.tables["pillars"].insert().values(id=1, name="Pilar prueba"))
        self.db.execute(metadata.tables["padstatus"].insert().values(id=1, name="Pendiente por Contratar"))
        self.db.execute(metadata.tables["acquisitions"].insert().values(
            id=10, activity_id=4, pid_id=1, person_id_implementer=96, status_id=1, appropriate_pending=1000,
        ))
        self.db.commit()
        self.aporte = AporteFpnCreate(adquisition_id=10, activity_id=4, pid_id=1, complementary_value=1000)

    def test_solo_nivel_cuatro_no_hojas_de_otros_niveles(self):
        self.assertEqual([a.id for a in Activities_list(self.db, 4)], [4])
        self.assertEqual({a.id for a in Activities_list(self.db)}, {5, 6})

    def test_persiste_campos_exactos_y_relee_etiquetas(self):
        FuentesService.guardar_aportes(12, [self.aporte], self.db)
        self.db.commit()
        self.db.expire_all()
        row = self.db.scalars(select(AgreementImplementer)).one()
        self.assertIsNone(row.agreement_id)
        self.assertEqual(row.implementer_id, 96)
        self.assertIsNone(row.is_leading)
        self.assertIsNone(row.label)
        self.assertEqual(row.id_previous_studies, 12)
        self.assertEqual(row.pid_id, 1)
        self.assertEqual(row.activity_id, 4)
        self.assertEqual(row.adquisition_id, 10)
        self.assertEqual(row.complementary_value, 1000)
        self.assertTrue(row.is_temporary)
        result = FuentesService.obtener_aportes(12, self.db)
        self.assertEqual(result[0].pid_name, "PID prueba")
        self.assertEqual(result[0].pillar_name, "Pilar prueba")
        self.assertEqual(result[0].activity_description, "Actividad 4")
        FuentesService.guardar_aportes(12, [self.aporte.model_copy(update={"complementary_value": 300})], self.db)
        self.db.commit()
        self.assertEqual(len(FuentesService.obtener_aportes(12, self.db)), 1)
        self.assertEqual(FuentesService.obtener_aportes(12, self.db)[0].complementary_value, 300)
        self.db.add(AgreementImplementer(
            id=100, agreement_id=7, id_previous_studies=12, implementer_id=96,
            complementary_value=50, is_temporary=True,
        ))
        self.db.flush()
        FuentesService.guardar_aportes(12, [], self.db)
        self.db.commit()
        self.assertEqual(FuentesService.obtener_aportes(12, self.db), [])
        self.assertIsNotNone(self.db.get(AgreementImplementer, 100))

    def test_api_detalle_por_id_y_guid_incluye_aportes_guardados(self):
        self.db.get(Acquisitions, 10).detail = "Detalle de adquisición"
        FuentesService.guardar_aportes(12, [self.aporte], self.db)
        self.db.commit()
        registro = SimpleNamespace(**{field: None for field in PreviousStudiesBase.model_fields})
        registro.id = 12
        registro.code = "EP-12"
        registro.guid = uuid4()
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[get_current_user_oid] = lambda: "usuario"
        with patch.object(studies.PreviousStudiesRepository, "obtener_por_id", return_value=registro), \
                patch.object(studies.PreviousStudiesRepository, "obtener_por_guid", return_value=registro), \
                patch.object(studies.AgreementRepository, "obtener_por_id_estudio_previo", return_value=None), \
                TestClient(app) as client:
            for url in ("/estudios-previos/12", f"/estudios-previos/{registro.guid}/detalle"):
                response = client.get(url)
                self.assertEqual(response.status_code, 200, response.text)
                aporte = response.json()["aportes_fpn"][0]
                self.assertEqual(aporte["adquisition_id"], 10)
                self.assertEqual(aporte["pid_name"], "PID prueba")
                self.assertEqual(aporte["complementary_value"], 1000)
                self.assertEqual(aporte["detail"], "Detalle de adquisición")
            self.db.get(Acquisitions, 10).detail = None
            self.db.commit()
            response = client.get(f"/estudios-previos/{registro.guid}/detalle")
            self.assertEqual(response.status_code, 200, response.text)
            self.assertIsNone(response.json()["aportes_fpn"][0]["detail"])

    def test_rechaza_exceso_duplicados_y_referencias_inconsistentes(self):
        for aportes, message in (
            ([self.aporte.model_copy(update={"complementary_value": 1001})], "superar"),
            ([self.aporte, self.aporte], "repetir"),
            ([self.aporte.model_copy(update={"pid_id": 2})], "corresponden"),
            ([self.aporte.model_copy(update={"adquisition_id": 99})], "disponible"),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    FuentesService.guardar_aportes(12, aportes, self.db)
                self.db.rollback()
                self.assertEqual(FuentesService.obtener_aportes(12, self.db), [])
        for value in (0, -1, 1.5):
            with self.assertRaises(ValidationError):
                AporteFpnCreate(adquisition_id=10, activity_id=4, pid_id=1, complementary_value=value)

    def test_revalida_implementadora_y_estado_al_guardar(self):
        acquisition = self.db.get(Acquisitions, 10)
        acquisition.person_id_implementer = 95
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "disponible"):
            FuentesService.guardar_aportes(12, [self.aporte], self.db)
        acquisition.person_id_implementer = 96
        acquisition.status_id = None
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "disponible"):
            FuentesService.guardar_aportes(12, [self.aporte], self.db)

    def test_creacion_integra_aportes_con_id_generado_y_rollback_en_error(self):
        registro = SimpleNamespace(**{field: None for field in PreviousStudiesBase.model_fields})
        registro.id = 12
        registro.capacity_assessment = SimpleNamespace(name="Evaluacion", code="EC", pillar=SimpleNamespace(person_id=3))
        registro.implementers = None
        usuario = SimpleNamespace(id=3, email=None)
        db = MagicMock()
        payload = PreviousStudiesCreate(aportes_fpn=[self.aporte])
        with patch.object(studies, "PreviousStudiesEntity", return_value=registro), \
                patch.object(studies.UsuariosRepository, "obtener_por_guid_msft", return_value=usuario), \
                patch.object(studies.UsuariosRepository, "obtener_por_person_id", return_value=usuario), \
                patch.object(studies.PreviousStudiesRepository, "numero_estudios_previos", return_value=0), \
                patch.object(studies.AgreementssService, "crear_agreement", return_value=ResponseRequest(solicitud_exitosa=True, identity=7)), \
                patch.object(studies.CapacityAssessments, "actualizar_estado", return_value=ResponseRequest(solicitud_exitosa=True, identity=1)), \
                patch.object(studies.SolicitudesAprobacionService, "obtener_categoria_aprobacion", return_value=1), \
                patch.object(studies.SolicitudesAprobacionService, "crear_solicitud_aprobacion", return_value=5), \
                patch.object(studies.FuentesService, "guardar_aportes") as guardar:
            response = studies.crearEstudioPrevio(payload, db, "usuario", BackgroundTasks())
            self.assertTrue(response.solicitud_exitosa, response.mensaje)
            guardar.assert_called_once_with(12, [self.aporte], db)
            db.reset_mock()
            guardar.side_effect = ValueError("El aporte no puede superar el valor por apropiar")
            response = studies.crearEstudioPrevio(payload, db, "usuario", BackgroundTasks())
            self.assertFalse(response.solicitud_exitosa)
            db.rollback.assert_called_once()
            db.commit.assert_not_called()
