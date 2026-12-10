import base64
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch
from zipfile import ZipFile

from fastapi import FastAPI
from fastapi.testclient import TestClient

from controllers import CapacityAssessmentsController
from database.database import get_db
from entity.attachment_agreement import Attachment_Agreement
from entity.capacity_assessments import CapacityAssessments
from entity.documents_types_agreements import DocumentsTypesAgreements
from services import AttachmentAgreementService as service


def ejemplos():
    workbook = BytesIO()
    with ZipFile(workbook, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("xl/workbook.xml", "<workbook/>")
    return {
        ".pdf": b"%PDF-1.7\ncontenido",
        ".xlsx": workbook.getvalue(),
        ".jpg": b"\xff\xd8\xff\xe0contenido",
        ".png": b"\x89PNG\r\n\x1a\ncontenido",
        ".bmp": b"BMcontenido",
    }


class CapacityAssessmentAttachmentsTests(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.base = Path(temporal.name)
        storage = patch.object(service, "ASSESSMENTS_DIR", self.base)
        storage.start()
        self.addCleanup(storage.stop)
        self.documento = SimpleNamespace(
            id=8, documents_types_agreements_id=3,
            path_document=None, attachment_name="anterior.pdf", observations="Anterior",
        )
        self.db = Mock()
        registros = {
            CapacityAssessments: SimpleNamespace(id=12, code="EC-2026-01"),
            DocumentsTypesAgreements: SimpleNamespace(id=3, code="SOPORTE"),
            Attachment_Agreement: self.documento,
        }
        self.db.query.side_effect = lambda entity: Mock(
            **{"filter.return_value.first.return_value": registros[entity]}
        )
        guardar = patch.object(service.AttachmentAgreementRepository, "save_attachment_agreement")
        self.registrar = guardar.start()
        self.addCleanup(guardar.stop)

        app = FastAPI()
        app.include_router(CapacityAssessmentsController.router)
        app.dependency_overrides[get_db] = lambda: self.db
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.url = "/evaluaciones-de-capacidades/guid-prueba"
        self.datos = {"documents_types_agreements_id": "3", "observations": "Soporte"}

    def test_crea_y_reemplaza_todos_los_formatos_por_multipart(self):
        for extension, contenido in ejemplos().items():
            with self.subTest(extension=extension):
                respuesta = self.client.post(
                    f"{self.url}/documento_asociado/archivo",
                    data=self.datos,
                    files={"archivo": (f"documento{extension.upper()}", contenido)},
                )
                self.assertEqual(respuesta.status_code, 200, respuesta.text)
                self.assertTrue(respuesta.json()["solicitud_exitosa"])
                registro = self.registrar.call_args.kwargs
                self.assertEqual(Path(registro["path_document"]).read_bytes(), contenido)
                self.assertTrue(registro["attachment_name"].endswith(extension))

                respuesta = self.client.put(
                    f"{self.url}/documentos/8/archivo",
                    data=self.datos,
                    files={"archivo": (f"reemplazo{extension}", contenido)},
                )
                self.assertEqual(respuesta.status_code, 200, respuesta.text)
                self.assertEqual(Path(self.documento.path_document).read_bytes(), contenido)
                self.assertTrue(self.documento.attachment_name.endswith(extension))

    def test_edita_sin_archivo_y_conserva_el_adjunto(self):
        self.documento.path_document = "anterior.pdf"
        respuesta = self.client.put(f"{self.url}/documentos/8/archivo", data=self.datos)
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        self.assertEqual(self.documento.path_document, "anterior.pdf")
        self.assertEqual(self.documento.observations, "Soporte")
        self.assertEqual(list(self.base.iterdir()), [])

    def test_carga_mayor_a_diez_mb_se_copia_en_bloques(self):
        contenido = b"%PDF" + b"x" * (10 * 1024 * 1024)
        with patch.object(service.shutil, "copyfileobj", wraps=service.shutil.copyfileobj) as copiar:
            respuesta = self.client.post(
                f"{self.url}/documento_asociado/archivo",
                data=self.datos,
                files={"archivo": ("grande.pdf", contenido)},
            )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        copiar.assert_called_once()
        self.assertEqual(copiar.call_args.kwargs["length"], 1024 * 1024)
        ruta = self.registrar.call_args.kwargs["path_document"]
        self.assertEqual(Path(ruta).read_bytes(), contenido)

    def test_rechaza_extension_firma_incorrecta_y_zip_que_no_es_excel(self):
        zip_generico = BytesIO()
        with ZipFile(zip_generico, "w") as archive:
            archive.writestr("otro.txt", "contenido")
        for nombre, contenido in [
            ("archivo.exe", b"%PDF-1.7"),
            ("archivo.png", b"%PDF-1.7"),
            ("archivo.xlsx", zip_generico.getvalue()),
            ("archivo.xlsx", b"no es zip"),
            ("archivo.pdf", b""),
        ]:
            for metodo, ruta in [
                (self.client.post, "documento_asociado/archivo"),
                (self.client.put, "documentos/8/archivo"),
            ]:
                with self.subTest(nombre=nombre, ruta=ruta):
                    respuesta = metodo(
                        f"{self.url}/{ruta}", data=self.datos,
                        files={"archivo": (nombre, contenido)},
                    )
                    self.assertEqual(respuesta.status_code, 400, respuesta.text)
        self.registrar.assert_not_called()
        self.assertEqual(list(self.base.iterdir()), [])

    def test_limite_exacto_de_dos_gb_sin_reservar_memoria_para_el_archivo(self):
        for size in [2 * 1024 ** 3, 2 * 1024 ** 3 + 1]:
            with self.subTest(size=size):
                archivo = Mock(wraps=BytesIO(b"%PDF-1.7"))
                archivo.tell.return_value = size
                if size == 2 * 1024 ** 3:
                    self.assertIs(service._preparar_archivo(None, "archivo.pdf", archivo), archivo)
                    archivo.read.assert_called_once_with(8)
                else:
                    with self.assertRaisesRegex(ValueError, "2 GB"):
                        service._preparar_archivo(None, "archivo.pdf", archivo)
                    archivo.read.assert_not_called()

    def test_ambas_rutas_aplican_el_limite_del_archivo(self):
        with patch.object(service, "MAX_FILE_SIZE_BYTES", 32):
            for metodo, ruta in [
                (self.client.post, "documento_asociado/archivo"),
                (self.client.put, "documentos/8/archivo"),
            ]:
                for size, estado in [(32, 200), (33, 400)]:
                    with self.subTest(ruta=ruta, size=size):
                        respuesta = metodo(
                            f"{self.url}/{ruta}", data=self.datos,
                            files={"archivo": ("archivo.pdf", b"%PDF" + b"x" * (size - 4))},
                        )
                        self.assertEqual(respuesta.status_code, estado, respuesta.text)

    def test_conserva_compatibilidad_con_json_base64(self):
        contenido = ejemplos()[".pdf"]
        respuesta = self.client.post(
            f"{self.url}/documento_asociado",
            json={
                "documents_types_agreements_id": 3,
                "observations": "Soporte",
                "attachment_name": "archivo.pdf",
                "base64_data": "data:application/pdf;base64," + base64.b64encode(contenido).decode(),
            },
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        ruta = self.registrar.call_args.kwargs["path_document"]
        self.assertEqual(Path(ruta).read_bytes(), contenido)

    def test_evaluacion_inexistente_devuelve_404(self):
        self.db.query.side_effect = None
        self.db.query.return_value.filter.return_value.first.return_value = None
        for metodo, ruta in [
            (self.client.post, "documento_asociado/archivo"),
            (self.client.put, "documentos/8/archivo"),
        ]:
            respuesta = metodo(
                f"{self.url}/{ruta}", data=self.datos,
                files={"archivo": ("archivo.pdf", b"%PDF-1.7")},
            )
            self.assertEqual(respuesta.status_code, 404, respuesta.text)


if __name__ == "__main__":
    unittest.main()
