import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

os.environ.setdefault("DATABASE_URL", "sqlite://")

import api
from sqlalchemy import Column, Integer, MetaData, Table, create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from dto.PreviousStudiesDTO import PreviousStudiesCreate
from entity.previous_studies import PreviousStudies
from services import PreviousStudiesService as studies


class ClasificacionEstudioTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", poolclass=StaticPool)
        metadata = MetaData()
        Table("previous_studies", metadata, *[
            Column(c.name, Integer() if c.primary_key else c.type, primary_key=c.primary_key)
            for c in PreviousStudies.__table__.columns
        ])
        metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        self.db.add(PreviousStudies(id=7, precedents="Texto", modality_id=2, agreement_type_id=3))
        self.db.commit()

    def actualizar(self, valores):
        with patch.object(studies.UsuariosRepository, "obtener_por_guid_msft", return_value=SimpleNamespace(id=3)), \
                patch.object(studies.AgreementRepository, "obtener_por_id_estudio_previo", return_value=self.acuerdo), \
                patch.object(studies.EjecucionAportesService, "guardar_seccion"):
            return studies.actualizar(7, PreviousStudiesCreate(**valores), self.db, "usuario", MagicMock())

    def test_actualiza_estudio_y_acuerdo_y_conserva_si_se_omite(self):
        self.acuerdo = SimpleNamespace(modality_id=2, agreement_type_id=3)
        respuesta = self.actualizar({"modality_id": 5, "agreement_type_id": 8})
        self.assertTrue(respuesta.solicitud_exitosa, respuesta.mensaje)
        self.assertEqual((self.db.get(PreviousStudies, 7).modality_id, self.db.get(PreviousStudies, 7).agreement_type_id), (5, 8))
        self.assertEqual((self.acuerdo.modality_id, self.acuerdo.agreement_type_id), (5, 8))
        respuesta = self.actualizar({})
        self.assertTrue(respuesta.solicitud_exitosa, respuesta.mensaje)
        self.assertEqual((self.db.get(PreviousStudies, 7).modality_id, self.db.get(PreviousStudies, 7).agreement_type_id), (5, 8))
        respuesta = self.actualizar({"modality_id": None})
        self.assertTrue(respuesta.solicitud_exitosa, respuesta.mensaje)
        self.assertIsNone(self.db.get(PreviousStudies, 7).modality_id)
        self.assertEqual(self.db.get(PreviousStudies, 7).agreement_type_id, 8)
        self.assertIsNone(self.acuerdo.modality_id)
        self.assertEqual(self.acuerdo.agreement_type_id, 8)

    def test_relectura_expone_ids_y_nombres(self):
        registro = self.db.get(PreviousStudies, 7)
        from entity.modalities import Modalities
        from entity.agreement_types import AgreementTypes
        registro.modality = Modalities(id=2, name="Modalidad")
        registro.agreement_type = AgreementTypes(id=3, name="Tipo de acuerdo")
        with patch.object(studies.PreviousStudiesRepository, "obtener_por_guid", return_value=registro), \
                patch.object(studies.AgreementRepository, "obtener_por_id_estudio_previo", return_value=None), \
                patch.object(studies.AportesEiService, "obtener", return_value=[]), \
                patch.object(studies.FuentesService, "obtener_aportes", return_value=[]), \
                patch.object(studies.EjecucionAportesService, "obtener", return_value=[]), \
                patch.object(studies.AgreementCoreService, "obtener", return_value=[]):
            detalle = studies.obtener_por_guid("guid", self.db)
        self.assertEqual((detalle.modality_id, detalle.modality), (2, "Modalidad"))
        self.assertEqual((detalle.agreement_type_id, detalle.agreement_type), (3, "Tipo de acuerdo"))


if __name__ == "__main__":
    unittest.main()
