import os
import unittest
from types import SimpleNamespace
from unittest.mock import PropertyMock, patch
from uuid import uuid4

os.environ.setdefault("DATABASE_URL", "sqlite://")

import api
from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine, event, text
from sqlalchemy.dialects.postgresql import CITEXT
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from controllers.ImplementersController import router
from controllers.PreviousStudiesController import router as studies_router
from database.database import get_db
from dependencies.auth_dependency import get_current_user_oid
from dto.AportesEiDTO import AporteEiCreate
from dto.PreviousStudiesDTO import PreviousStudiesCreate
from dto.ResponseRequest import ResponseRequest
from entity.agreement_implementer import AgreementImplementer
from entity.agreement_implementer_execution import AgreementImplementerExecution
from entity.acquisitions import Acquisitions
from entity.activities import Activities
from entity.Pidss import Pids
from entity.pillars import Pillars
from entity.padstatus import PadStatus
from entity.implementers import Implementers
from entity.previous_studies import PreviousStudies
from entity.risks import Risks
from exceptions import PruebaCreationError, PruebaNotFoundError
from repository import AportesEiRepository, ImplementersRepository
from services import AportesEiService, PreviousStudiesService as studies


class AportesEiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool,
        )
        metadata = MetaData()
        Table("implementers", metadata, *[
            Column(c.name, Integer() if c.primary_key else
                   String() if isinstance(c.type, CITEXT) else c.type,
                   primary_key=c.primary_key)
            for c in Implementers.__table__.columns
        ])
        Table("agreement_implementer", metadata, *[
            Column(c.name, Integer() if c.primary_key else c.type, primary_key=c.primary_key)
            for c in AgreementImplementer.__table__.columns
        ])
        for model in (AgreementImplementerExecution, Acquisitions, Activities, Pids, Pillars, PadStatus):
            Table(model.__tablename__, metadata, *[
                Column(c.name, Integer() if c.primary_key else
                       String() if isinstance(c.type, CITEXT) else c.type, primary_key=c.primary_key)
                for c in model.__table__.columns
            ])
        metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        self.db.add_all([
            Implementers(id=1, name="Entidad Ambiental", acronym="EA", identification_number=123,
                         identification_type=1),
            Implementers(id=2, name="Fundacion 100%", acronym="F100", identification_number=456,
                         identification_type=1),
        ])
        self.db.commit()

    def test_busqueda_por_nit_nombre_acronimo_y_comodin_literal(self):
        for nit, nombre, esperado in [
            ("123", None, [1]), (None, "ambiental", [1]), (None, "ea", [1]),
            (None, "%", [2]), ("123", "F100", [1, 2]), (None, "inexistente", []),
        ]:
            with self.subTest(nit=nit, nombre=nombre):
                rows = ImplementersRepository.buscar(self.db, nit, nombre)
                self.assertEqual([r.id for r in rows], esperado)

    def test_endpoint_buscar_valida_filtros_y_devuelve_identificacion(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[get_current_user_oid] = lambda: "usuario"
        with TestClient(app) as client:
            self.assertEqual(client.get("/implementadoras/buscar").status_code, 422)
            self.assertEqual(client.get("/implementadoras/buscar?nit=abc").status_code, 422)
            response = client.get("/implementadoras/buscar?nit=123")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), [{
                "id": 1, "name": "Entidad Ambiental", "acronym": "EA",
                "identification_number": "123",
            }])

    def test_persistencia_relectura_y_limpieza_no_alteran_fpn_ni_otros_estudios(self):
        self.db.execute(text("""
            INSERT INTO agreement_implementer
                (id, implementer_id, id_previous_studies, complementary_value,
                 pid_id, activity_id, adquisition_id, is_temporary)
            VALUES (1, 96, 7, 500, 2, 3, 4, true), (2, 1, 8, 200, NULL, NULL, NULL, true)
        """))
        AportesEiService.guardar(7, [AporteEiCreate(implementer_id=1, complementary_value=100)], self.db)
        self.db.commit()
        aporte = AportesEiService.obtener(7, self.db)[0]
        self.assertEqual((aporte.name, aporte.complementary_value), ("Entidad Ambiental", 100))
        row = self.db.execute(text("""
            SELECT * FROM agreement_implementer WHERE id=:id
        """), {"id": aporte.id}).mappings().one()
        for field in ("agreement_id", "is_leading", "label", "pid_id", "activity_id", "adquisition_id"):
            self.assertIsNone(row[field])
        self.assertTrue(row["is_temporary"])
        AportesEiService.guardar(7, [], self.db)
        self.db.commit()
        self.assertEqual(AportesEiService.obtener(7, self.db), [])
        self.assertEqual(self.db.execute(text("SELECT id FROM agreement_implementer ORDER BY id")).scalars().all(), [1, 2])

    def test_validacion_previa_y_rollback_preservan_aportes(self):
        aporte = AporteEiCreate(implementer_id=1, complementary_value=100)
        AportesEiService.guardar(7, [aporte], self.db)
        self.db.commit()
        for invalidos in ([aporte, aporte], [AporteEiCreate(implementer_id=999, complementary_value=1)]):
            with self.assertRaises(ValueError):
                AportesEiService.guardar(7, invalidos, self.db)
            self.assertEqual(len(AportesEiService.obtener(7, self.db)), 1)
        AportesEiService.guardar(7, [], self.db)
        self.db.rollback()
        self.assertEqual(len(AportesEiService.obtener(7, self.db)), 1)
        for monto in (0, -1, 1.5, 9007199254740992):
            with self.assertRaises(ValidationError):
                AporteEiCreate(implementer_id=1, complementary_value=monto)

    def test_repositorio_confirma_y_refresca_entidad_por_defecto(self):
        aporte = AgreementImplementer(
            implementer_id=1, complementary_value=150,
            id_previous_studies=7, is_temporary=True,
        )
        with patch.object(self.db, "commit", wraps=self.db.commit) as commit, \
                patch.object(self.db, "refresh", wraps=self.db.refresh) as refresh:
            registros = AportesEiRepository.reemplazar(7, [aporte], self.db)
        commit.assert_called_once()
        refresh.assert_called_once_with(aporte)
        self.assertEqual(registros, [aporte])
        self.assertIsNotNone(aporte.id)
        self.db.rollback()
        self.assertEqual(AportesEiService.obtener(7, self.db)[0].complementary_value, 150)

    def test_error_de_escritura_revierte_el_reemplazo_y_se_propaga(self):
        AportesEiService.guardar(7, [AporteEiCreate(implementer_id=1, complementary_value=100)], self.db)
        self.db.commit()
        with patch.object(self.db, "add", side_effect=RuntimeError("Fallo al guardar")), \
                self.assertLogs(level="ERROR") as logs, \
                self.assertRaises(PruebaCreationError):
            AportesEiService.guardar(7, [AporteEiCreate(implementer_id=2, complementary_value=200)], self.db)
        self.assertIn("Fallo al guardar", logs.output[0])
        aportes = AportesEiService.obtener(7, self.db)
        self.assertEqual([(a.implementer_id, a.complementary_value) for a in aportes], [(1, 100)])

    def test_error_de_lectura_se_registra_y_se_propaga(self):
        with patch.object(self.db, "query", side_effect=RuntimeError("Fallo al consultar")), \
                self.assertLogs(level="ERROR") as logs, \
                self.assertRaises(PruebaNotFoundError):
            AportesEiRepository.listar(7, self.db)
        self.assertIn("Fallo al consultar", logs.output[0])

    def test_creacion_entidad_reutilizada_guarda_campos_del_formulario(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[get_current_user_oid] = lambda: "usuario"
        payload = {
            "name": "Nueva entidad", "acronym": "NE", "identification_type": 1,
            "identification_number": "9876543210", "identification_dv": 3,
            "description": "Descripcion", "phone": "00123456", "address": "Direccion",
            "email": "entidad@example.org", "web_page": "https://example.org",
            "manager": "Representante", "is_international": True,
            "type_id": None, "sicof_name": "Sicof",
        }
        with TestClient(app) as client:
            response = client.post("/implementadoras", json=payload)
            self.assertEqual(response.status_code, 200, response.text)
            creado = self.db.get(Implementers, response.json()["identity"])
            for field, value in payload.items():
                self.assertEqual(getattr(creado, field), int(value) if field == "identification_number" else value)
            self.assertEqual(client.get("/implementadoras/buscar?nit=9876543210").json()[0]["id"], creado.id)

    def crear_tabla_estudios(self):
        metadata = MetaData()
        Table("previous_studies", metadata, *[
            Column(c.name, Integer() if c.primary_key else c.type, primary_key=c.primary_key)
            for c in PreviousStudies.__table__.columns
        ])
        metadata.create_all(self.engine)

    def test_creacion_persiste_riesgos_y_revierte_si_falla_el_estudio(self):
        self.crear_tabla_estudios()
        metadata = MetaData()
        Table("risks", metadata, *[
            Column(c.name, Integer() if c.primary_key else c.type, primary_key=c.primary_key)
            for c in Risks.__table__.columns
        ])
        metadata.create_all(self.engine)
        usuario = SimpleNamespace(id=3, email=None)
        capacity = SimpleNamespace(name="Evaluacion", code="EC-1", pillar=SimpleNamespace(person_id=3))
        payload = PreviousStudiesCreate(riesgos=[
            {"risk": "Riesgo 1", "mitigation": "Medida 1"},
            {"risk": "Riesgo 2", "mitigation": "Medida 2"},
        ])
        with patch.object(studies.UsuariosRepository, "obtener_por_guid_msft", return_value=usuario), \
                patch.object(studies.UsuariosRepository, "obtener_por_person_id", return_value=usuario), \
                patch.object(studies.PreviousStudiesRepository, "numero_estudios_previos", return_value=0), \
                patch.object(PreviousStudies, "capacity_assessment", new_callable=PropertyMock, return_value=capacity), \
                patch.object(studies.AgreementssService, "crear_agreement",
                             return_value=ResponseRequest(solicitud_exitosa=True, identity=7)), \
                patch.object(studies.CapacityAssessments, "actualizar_estado",
                             return_value=ResponseRequest(solicitud_exitosa=True, identity=1)), \
                patch.object(studies.SolicitudesAprobacionService, "obtener_categoria_aprobacion", return_value=1), \
                patch.object(studies.SolicitudesAprobacionService, "crear_solicitud_aprobacion", return_value=5):
            respuesta = studies.crearEstudioPrevio(payload, self.db, "usuario", BackgroundTasks())
            self.assertTrue(respuesta.solicitud_exitosa, respuesta.mensaje)
            riesgos = self.db.query(Risks).order_by(Risks.id).all()
            self.assertEqual([(r.risk, r.mitigation, r.previous_studies_id) for r in riesgos], [
                ("Riesgo 1", "Medida 1", respuesta.identity),
                ("Riesgo 2", "Medida 2", respuesta.identity),
            ])
            with patch.object(studies.AgreementssService, "crear_agreement",
                              side_effect=ValueError("Error al crear acuerdo")):
                respuesta = studies.crearEstudioPrevio(payload, self.db, "usuario", BackgroundTasks())
            self.assertFalse(respuesta.solicitud_exitosa)
            self.assertEqual(self.db.query(PreviousStudies).count(), 1)
            self.assertEqual(self.db.query(Risks).count(), 2)

            def fallar_insercion_riesgos(conn, cursor, statement, parameters, context, executemany):
                if statement.lstrip().upper().startswith("INSERT INTO RISKS"):
                    raise SQLAlchemyError("Error al insertar riesgos")

            event.listen(self.engine, "before_cursor_execute", fallar_insercion_riesgos)
            try:
                respuesta = studies.crearEstudioPrevio(payload, self.db, "usuario", BackgroundTasks())
            finally:
                event.remove(self.engine, "before_cursor_execute", fallar_insercion_riesgos)
            self.assertFalse(respuesta.solicitud_exitosa)
            self.assertEqual(self.db.query(PreviousStudies).count(), 1)
            self.assertEqual(self.db.query(Risks).count(), 2)

    def test_riesgos_temporales_requieren_descripcion_y_mitigacion(self):
        for riesgo in [
            {"risk": "", "mitigation": "Medida"},
            {"risk": "Riesgo", "mitigation": ""},
            {"risk": "Riesgo"},
        ]:
            with self.subTest(riesgo=riesgo), self.assertRaises(ValidationError):
                PreviousStudiesCreate(riesgos=[riesgo])

    def test_creacion_estudio_persiste_aporte_y_revierte_si_entidad_no_existe(self):
        self.crear_tabla_estudios()
        usuario = SimpleNamespace(id=3, email=None)
        capacity = SimpleNamespace(name="Evaluacion", code="EC-1", pillar=SimpleNamespace(person_id=3))
        with patch.object(studies.UsuariosRepository, "obtener_por_guid_msft", return_value=usuario), \
                patch.object(studies.UsuariosRepository, "obtener_por_person_id", return_value=usuario), \
                patch.object(studies.PreviousStudiesRepository, "numero_estudios_previos", return_value=0), \
                patch.object(PreviousStudies, "capacity_assessment", new_callable=PropertyMock, return_value=capacity), \
                patch.object(studies.AgreementssService, "crear_agreement",
                             return_value=ResponseRequest(solicitud_exitosa=True, identity=7)), \
                patch.object(studies.CapacityAssessments, "actualizar_estado",
                             return_value=ResponseRequest(solicitud_exitosa=True, identity=1)), \
                patch.object(studies.SolicitudesAprobacionService, "obtener_categoria_aprobacion", return_value=1), \
                patch.object(studies.SolicitudesAprobacionService, "crear_solicitud_aprobacion", return_value=5):
            payload = PreviousStudiesCreate(aportes_ei=[
                AporteEiCreate(implementer_id=1, complementary_value=300),
            ])
            response = studies.crearEstudioPrevio(payload, self.db, "usuario", BackgroundTasks())
            self.assertTrue(response.solicitud_exitosa, response.mensaje)
            self.assertEqual(AportesEiService.obtener(response.identity, self.db)[0].complementary_value, 300)
            payload.aportes_ei = [AporteEiCreate(implementer_id=999, complementary_value=300)]
            response = studies.crearEstudioPrevio(payload, self.db, "usuario", BackgroundTasks())
            self.assertFalse(response.solicitud_exitosa)
            self.assertEqual(self.db.query(PreviousStudies).count(), 1)

    def test_actualizacion_y_detalle_conservan_aportes_y_payload_antiguo(self):
        self.crear_tabla_estudios()
        guid = uuid4()
        self.db.add(PreviousStudies(id=7, guid=guid, precedents="Antecedentes"))
        self.db.commit()
        app = FastAPI()
        app.include_router(studies_router)
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[get_current_user_oid] = lambda: "usuario"
        with patch.object(studies.UsuariosRepository, "obtener_por_guid_msft",
                          return_value=SimpleNamespace(id=3)), \
                patch.object(studies.PreviousStudiesRepository, "obtener_por_guid",
                             side_effect=lambda guid, db: db.get(PreviousStudies, 7)), \
                patch.object(studies.AgreementRepository, "obtener_por_id_estudio_previo",
                             return_value=None), TestClient(app) as client:
            payload = {"aportes_ei": [{"implementer_id": 1, "complementary_value": 750}]}
            response = client.put(f"/estudios-previos/{guid}", json=payload)
            self.assertEqual(response.status_code, 200, response.text)
            for url in (f"/estudios-previos/{guid}/detalle", "/estudios-previos/7"):
                response = client.get(url)
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["aportes_ei"][0]["complementary_value"], 750)
            response = client.put(f"/estudios-previos/{guid}", json={})
            self.assertTrue(response.json()["solicitud_exitosa"], response.text)
            self.assertEqual(len(AportesEiService.obtener(7, self.db)), 1)
            response = client.put(f"/estudios-previos/{guid}", json={
                "aportes_ei": [{"implementer_id": 999, "complementary_value": 50}],
            })
            self.assertFalse(response.json()["solicitud_exitosa"], response.text)
            self.assertEqual(AportesEiService.obtener(7, self.db)[0].complementary_value, 750)
            response = client.put(f"/estudios-previos/{guid}", json={"aportes_ei": []})
            self.assertTrue(response.json()["solicitud_exitosa"], response.text)
            self.assertEqual(AportesEiService.obtener(7, self.db), [])


if __name__ == "__main__":
    unittest.main()
