import os
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from docx import Document

os.environ.setdefault("DATABASE_URL", "sqlite://")

from services import PreviousStudiesDocumentService, PreviousStudiesService


@pytest.mark.parametrize(
    "tiene_evaluacion, tiene_pilar, correo, pid",
    [
        (True, True, None, "PID 1"),
        (True, True, "lider@example.org", None),
        (True, False, None, None),
        (False, False, None, None),
    ],
)
def test_formato_ep_con_datos_opcionales_de_evaluacion(
    tmp_path, tiene_evaluacion, tiene_pilar, correo, pid
):
    directorio = tmp_path / "soportes/acuerdos/estudios_previos/template"
    directorio.mkdir(parents=True)
    plantilla = Document()
    plantilla.add_paragraph("Pilar: <<PILLAR>> / <<PILLAR_DESCRIPTION>>")
    plantilla.add_paragraph("Correo: <<PILLAR_LEADER_EMAIL>>")
    plantilla.add_paragraph("PID: <<PID>>")
    plantilla.save(directorio / "EPCC.docx")

    lider = SimpleNamespace(
        first_name="Ana", other_name=None, last_name="Rojas", other_last_name=None, email=correo,
    ) if correo else None
    evaluacion = SimpleNamespace(
        pillar_id=2 if tiene_pilar else None,
        pillar=SimpleNamespace(description="Pilar 2", person=lider) if tiene_pilar else None,
        pid=SimpleNamespace(name=pid) if pid else None,
    ) if tiene_evaluacion else None
    estudio = SimpleNamespace(
        id=12, code="EP-2026-03", modality_id=3, agreement_type_id=None,
        capacity_assessment=evaluacion, risks=[], precedents=None, justification=None,
        scope=None, overall_objective=None, term="12", obligations=None, supervisor=None,
        total_value=100, contributions_fpn=75, contributions_ei=25,
        total_value_executes_ei=25, total_value_executes_fpn=75,
        contact_ei=None, participants_ei=None, implementers=None,
    )
    with (
        patch.object(PreviousStudiesDocumentService, "STORAGE_PATH", str(tmp_path)),
        patch.object(PreviousStudiesService.PreviousStudiesRepository, "obtener_por_guid", return_value=estudio),
        patch.object(PreviousStudiesService.AgreementRepository, "obtener_por_id_estudio_previo", return_value=None),
        patch.object(PreviousStudiesService.FuentesService, "obtener_aportes", return_value=[]),
        patch.object(PreviousStudiesService.AportesEiService, "obtener", return_value=[]),
    ):
        salida = PreviousStudiesService.obtener_formato_ep("guid-prueba", Mock())

    assert [parrafo.text for parrafo in Document(salida).paragraphs] == [
        "Pilar: 2 / Pilar 2" if tiene_pilar else "Pilar:  / ",
        f"Correo: {correo or ''}",
        f"PID: {pid or ''}",
    ]
