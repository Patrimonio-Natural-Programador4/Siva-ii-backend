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
from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine, text
from sqlalchemy.dialects.postgresql import CITEXT
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from controllers.ImplementersController import router
from controllers.PreviousStudiesController import router as studies_router
from database.database import get_db
from dependencies.auth_dependency import get_current_user_oid
from dto.AportesEiDTO import AporteEiCreate
from dto.PreviousStudiesDTO import PreviousStudiesCreate
from dto.ResponseRequest import ResponseRequest
from entity.implementers import Implementers
from entity.previous_studies import PreviousStudies
from repository import ImplementersRepository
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
        metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        self.db.execute(text("""
            CREATE TABLE agreement_implementer (
                id INTEGER PRIMARY KEY, agreement_id INTEGER, implementer_id INTEGER,
                is_leading BOOLEAN, label TEXT, complementary_value BIGINT,
                id_previous_studies INTEGER, pid_id INTEGER, activity_id INTEGER,
                adquisition_id INTEGER, is_temporary BOOLEAN
            )
        """))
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
