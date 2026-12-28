import os
import shutil
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from docx import Document
from fastapi import FastAPI
from fastapi.testclient import TestClient
from num2words import num2words

from dto.AportesEiDTO import AporteEiBase
from dto.FuentesDTO import AporteFpnBase
from services import PreviousStudiesDocumentService, PreviousStudiesService


@pytest.fixture
def estudio():
    return SimpleNamespace(
        id=12, code="EP-2026-03", modality_id=1, agreement_type_id=None,
        capacity_assessment=SimpleNamespace(pillar_id=4, pillar=None, pid=None),
        risks=[], precedents=None, justification=None, scope=None, overall_objective=None,
        term="12", obligations=None, supervisor=None, total_value=999999,
        contributions_fpn=888888, contributions_ei=777777, total_value_executes_ei=0,
        total_value_executes_fpn=0, contact_ei=None, participants_ei=None, implementers=None,
    )


def fuentes():
    return [
        AporteFpnBase(id=1, adquisition_id=11, pid_id=3, activity_id=4,
                      complementary_value=30000000, pid_name="PID IV", pillar_name="Pilar 6",
                      activity_code="6.4.1.0", activity_description="No incluir descripcion"),
        AporteFpnBase(id=2, adquisition_id=12, pid_id=3, activity_id=5,
                      complementary_value=80000000, pid_name="PID III", pillar_name="Pilar 3",
                      activity_code="3.4.1.0", activity_description="Otra descripcion"),
    ]


def entidades():
    return [
        AporteEiBase(id=1, implementer_id=1, name="Entidad A", acronym="EA", complementary_value=5000000),
        AporteEiBase(id=2, implementer_id=2, name="Entidad B", acronym="EB", complementary_value=7000000),
    ]


def test_totales_y_tabla_en_plantilla_epsap4(tmp_path, estudio):
    directorio = tmp_path / "soportes/acuerdos/estudios_previos/template"
    directorio.mkdir(parents=True)
    plantilla = Document()
    plantilla.add_paragraph("<<VALOR_TOTAL>> / <<VALOR_TOTAL_LETRAS>>")
    plantilla.add_paragraph("<<APORTES_EI>> / <<APORTES_EI_LETRAS>>")
    plantilla.add_paragraph("<<TABLA_APORTES_FPN>>")
    plantilla.save(directorio / "EPSAP4.docx")
    with (
        patch.object(PreviousStudiesDocumentService, "STORAGE_PATH", str(tmp_path)),
        patch.object(PreviousStudiesService.PreviousStudiesRepository, "obtener_por_guid", return_value=estudio),
        patch.object(PreviousStudiesService.AgreementRepository, "obtener_por_id_estudio_previo", return_value=None),
        patch.object(PreviousStudiesService.FuentesService, "obtener_aportes", return_value=fuentes()),
        patch.object(PreviousStudiesService.AportesEiService, "obtener", return_value=entidades()),
    ):
        salida = PreviousStudiesService.obtener_formato_ep("guid", Mock())
    documento = Document(salida)
    assert documento.paragraphs[0].text == f"122.000.000,00 / {num2words(122000000, lang='es_CO')}"
    assert documento.paragraphs[1].text == f"12.000.000,00 / {num2words(12000000, lang='es_CO')}"
    tabla = documento.tables[0]
    assert [celda.text for celda in tabla.rows[0].cells] == ["PID", "PILAR", "No. de Actividad", "Aportes FPN"]
    assert [celda.text for celda in tabla.rows[1].cells] == ["PID IV", "Pilar 6", "6.4.1.0", "30.000.000"]
    assert [celda.text for celda in tabla.rows[2].cells] == ["PID III", "Pilar 3", "3.4.1.0", "80.000.000"]
    assert tabla.rows[3].cells[0].text == "Total"
    assert tabla.rows[3].cells[3].text == "110.000.000"
    assert "No incluir descripcion" not in "\n".join(p.text for p in documento.paragraphs)
    assert "<<TABLA_APORTES_FPN>>" not in "\n".join(p.text for p in documento.paragraphs)


def test_sin_aportes_los_marcadores_son_cero_y_tabla_tiene_total(tmp_path, estudio):
    directorio = tmp_path / "soportes/acuerdos/estudios_previos/template"
    directorio.mkdir(parents=True)
    plantilla = Document()
    plantilla.add_paragraph("<<VALOR_TOTAL>> / <<VALOR_TOTAL_LETRAS>>")
    plantilla.add_paragraph("<<APORTES_EI>> / <<APORTES_EI_LETRAS>>")
    plantilla.add_paragraph("<<TABLA_APORTES_FPN>>")
    plantilla.save(directorio / "EPSAP4.docx")
    with (
        patch.object(PreviousStudiesDocumentService, "STORAGE_PATH", str(tmp_path)),
        patch.object(PreviousStudiesService.PreviousStudiesRepository, "obtener_por_guid", return_value=estudio),
        patch.object(PreviousStudiesService.AgreementRepository, "obtener_por_id_estudio_previo", return_value=None),
        patch.object(PreviousStudiesService.FuentesService, "obtener_aportes", return_value=[]),
        patch.object(PreviousStudiesService.AportesEiService, "obtener", return_value=[]),
    ):
        salida = PreviousStudiesService.obtener_formato_ep("guid", Mock())
    documento = Document(salida)
    assert documento.paragraphs[0].text == "0,00 / cero"
    assert documento.paragraphs[1].text == "0,00 / cero"
    assert len(documento.tables[0].rows) == 2
    assert documento.tables[0].rows[1].cells[3].text == "0"


def test_plantilla_epsap4_real_inserta_tabla_en_el_marcador(tmp_path, estudio):
    directorio = tmp_path / "soportes/acuerdos/estudios_previos/template"
    directorio.mkdir(parents=True)
    original = Path(__file__).resolve().parents[1] / "soportes/acuerdos/estudios_previos/template/EPSAP4.docx"
    shutil.copyfile(original, directorio / "EPSAP4.docx")
    with (
        patch.object(PreviousStudiesDocumentService, "STORAGE_PATH", str(tmp_path)),
        patch.object(PreviousStudiesService.PreviousStudiesRepository, "obtener_por_guid", return_value=estudio),
        patch.object(PreviousStudiesService.AgreementRepository, "obtener_por_id_estudio_previo", return_value=None),
        patch.object(PreviousStudiesService.FuentesService, "obtener_aportes", return_value=fuentes()),
        patch.object(PreviousStudiesService.AportesEiService, "obtener", return_value=entidades()),
    ):
        salida = PreviousStudiesService.obtener_formato_ep("guid", Mock())
    documento = Document(salida)
    tabla = next(t for t in documento.tables if t.cell(0, 0).text == "PID")
    assert tabla.cell(2, 2).text == "3.4.1.0"
    assert tabla.cell(3, 3).text == "110.000.000"
    assert tabla.cell(0, 0).paragraphs[0].runs[0].bold
    assert tabla.cell(3, 0).paragraphs[0].runs[0].bold
    texto = "\n".join(p.text for p in documento.paragraphs)
    assert "<<TABLA_APORTES_FPN>>" not in texto
    assert "<<VALOR_TOTAL>>" not in texto
    assert "<<APORTES_EI>>" not in texto
    assert "122.000.000,00" in texto
    assert "12.000.000,00" in texto


def test_minuta_real_reutiliza_diccionario_y_se_separa_del_formato_ep(tmp_path, estudio):
    directorio = tmp_path / "soportes/acuerdos/estudios_previos/template"
    directorio.mkdir(parents=True)
    origen = Path(__file__).resolve().parents[1] / "soportes/acuerdos/estudios_previos/template"
    shutil.copyfile(origen / "MINUTA_SAP4.docx", directorio / "MINUTA_SAP4.docx")
    shutil.copyfile(origen / "EPSAP4.docx", directorio / "EPSAP4.docx")
    with (
        patch.object(PreviousStudiesDocumentService, "STORAGE_PATH", str(tmp_path)),
        patch.object(PreviousStudiesService.PreviousStudiesRepository, "obtener_por_guid", return_value=estudio),
        patch.object(PreviousStudiesService.AgreementRepository, "obtener_por_id_estudio_previo", return_value=None),
        patch.object(PreviousStudiesService.FuentesService, "obtener_aportes", return_value=fuentes()),
        patch.object(PreviousStudiesService.AportesEiService, "obtener", return_value=entidades()),
    ):
        minuta = PreviousStudiesService.obtener_formato_ep("guid", Mock(), "minuta")
        ep = PreviousStudiesService.obtener_formato_ep("guid", Mock(), "ep")
    assert minuta != ep
    assert "MINUTA_SAP4" in minuta.name
    assert "EPSAP4" in ep.name
    texto = "\n".join(p.text for p in Document(minuta).paragraphs)
    assert "122.000.000,00" in texto
    assert "12.000.000,00" in texto
    assert "<<VALOR_TOTAL>>" not in texto
    assert "<<APORTES_EI>>" not in texto


def test_endpoint_formato_acepta_tipo_y_mantiene_url_anterior(tmp_path):
    from controllers.PreviousStudiesController import router
    from database.database import get_db
    from dependencies.auth_dependency import get_current_user_oid

    archivo = tmp_path / "minuta.docx"
    Document().save(archivo)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: Mock()
    app.dependency_overrides[get_current_user_oid] = lambda: "usuario"
    with patch.object(PreviousStudiesService, "obtener_formato_ep", return_value=archivo) as obtener, TestClient(app) as cliente:
        for ruta, tipo in (("/estudios-previos/formato/guid?tipo=minuta", "minuta"),
                           ("/estudios-previos/formato/guid?tipo=ep", "ep"),
                           ("/estudios-previos/formato/guid", "ep"),
                           ("/estudios-previos/formato-ep/guid", "ep")):
            respuesta = cliente.get(ruta)
            assert respuesta.status_code == 200
            assert respuesta.content == archivo.read_bytes()
            assert obtener.call_args.args[2] == tipo
        assert cliente.get("/estudios-previos/formato/guid?tipo=otro").status_code == 422
