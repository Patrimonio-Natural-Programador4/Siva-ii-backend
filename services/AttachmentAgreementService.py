import os
import re
import base64
import logging
import binascii
import shutil
from io import BytesIO
from typing import BinaryIO
from zipfile import BadZipFile, ZipFile
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session
from dto.ResponseRequest import ResponseRequest
from repository import AttachmentAgreementRepository

from entity.attachment_agreement import Attachment_Agreement
from entity.documents_types_agreements import DocumentsTypesAgreements

logger = logging.getLogger(__name__)

# Directorio base de soportes, relativo a la raíz del proyecto backend
BASE_DIR = Path(__file__).parent.parent
ASSESSMENTS_DIR = BASE_DIR / "soportes" / "acuerdos" / "evaluacion_capacidades"

MAX_FILE_SIZE_BYTES = 2 * 1024 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".xlsx", ".jpg", ".png", ".bmp"}


def _decodificar_base64(base64_data: str) -> bytes:
    if "," in base64_data:
        base64_data = base64_data.split(",", 1)[1]
    return base64.b64decode(base64_data)


def _preparar_archivo(
    base64_data: str | None,
    nombre_original: str | None,
    archivo: BinaryIO | None = None,
) -> BinaryIO:
    extension = Path(nombre_original or "documento.pdf").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Extensión de archivo {extension} no permitida")

    if archivo is None:
        if not base64_data:
            raise ValueError("Debe seleccionar un archivo")
        try:
            archivo = BytesIO(_decodificar_base64(base64_data))
        except (binascii.Error, ValueError) as exc:
            raise ValueError("Error al decodificar el archivo Base64") from exc

    archivo.seek(0, os.SEEK_END)
    size = archivo.tell()
    archivo.seek(0)
    if size > MAX_FILE_SIZE_BYTES:
        raise ValueError("El archivo excede el tamaño máximo permitido de 2 GB")

    cabecera = archivo.read(8)
    firmas = {
        ".pdf": b"%PDF",
        ".jpg": b"\xff\xd8\xff",
        ".png": b"\x89PNG\r\n\x1a\n",
        ".bmp": b"BM",
    }
    if extension == ".xlsx":
        try:
            with ZipFile(archivo) as workbook:
                nombres = set(workbook.namelist())
                valido = {"[Content_Types].xml", "xl/workbook.xml"} <= nombres
        except BadZipFile:
            valido = False
    else:
        valido = cabecera.startswith(firmas[extension])
    archivo.seek(0)
    if not valido:
        raise ValueError(
            f"El contenido del archivo no corresponde a la extensión {extension}"
        )
    return archivo


def _sanitizar_codigo_evaluacion(codigo_evaluacion_capacidad: str) -> str:
    sanitized = "".join(
        c for c in codigo_evaluacion_capacidad if c.isalnum() or c == "-"
    )
    if not sanitized:
        raise ValueError(
            "Código de evaluacion de capacidad inválido después de sanitización"
        )
    return sanitized


def guardar_documento_evaluacion_capacidad(
    codigo_evaluacion_capacidad: str,
    base64_data: str | None,
    db: Session,
    capacity_assessments_id: int,
    nombre_original: str | None = None,
    documents_types_agreements_id: int | None = None,
    observaciones: str | None = None,
    archivo: BinaryIO | None = None,
) -> str:
    archivo = _preparar_archivo(base64_data, nombre_original, archivo)

    # Sanitizar código del viaje para nombre de carpeta
    codigo_sanitizado = _sanitizar_codigo_evaluacion(codigo_evaluacion_capacidad)

    # Construir ruta de la carpeta del viaje
    carpeta_evaluacion_capacidad = ASSESSMENTS_DIR / codigo_sanitizado

    # Validar que la ruta resuelta no escape del directorio base (prevención path traversal)
    carpeta_resuelta = carpeta_evaluacion_capacidad.resolve()
    evaluacion_capacidad_resuelta = ASSESSMENTS_DIR.resolve()
    if not str(carpeta_resuelta).startswith(
        str(evaluacion_capacidad_resuelta) + os.sep
    ):
        raise ValueError("Ruta de destino inválida")

    # Crear carpeta si no existe
    carpeta_evaluacion_capacidad.mkdir(parents=True, exist_ok=True)

    # Generar nombre del archivo con nueva convención
    fecha_hora = datetime.now().strftime("%Y%m%d%H%M")

    if not nombre_original:
        nombre_base = "DOCUMENTO_EVALUACION"
        extension = ".pdf"
    else:
        nombre_original_base, extension = os.path.splitext(nombre_original)
        nombre_base = nombre_original_base.upper()
        nombre_base = "".join(c if c.isalnum() else "_" for c in nombre_base)
        # Quitar la redundancia de fecha previa si la hay
        nombre_base = re.sub(r"_+[\d_]+$", "", nombre_base)

    if extension.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Extensión de archivo {extension} no permitida")

    tipo_documento = (
        db.query(DocumentsTypesAgreements)
        .filter(DocumentsTypesAgreements.id == documents_types_agreements_id)
        .first()
    )
    if tipo_documento is None or not tipo_documento.code:
        raise ValueError(
            f"Tipo de documento no válido: {documents_types_agreements_id}"
        )

    prefijo = tipo_documento.code.strip().upper()

    nombre_archivo = f"{prefijo}_{fecha_hora}{extension.lower()}"
    ruta_archivo = carpeta_evaluacion_capacidad / nombre_archivo

    # Escribir archivo en disco
    with ruta_archivo.open("wb") as destino:
        shutil.copyfileobj(archivo, destino, length=1024 * 1024)
    logger.info(f"Archivo guardado: {ruta_archivo}")

    # Registrar en BD a través del repositorio (sin sobreescribir los anteriores)
    AttachmentAgreementRepository.save_attachment_agreement(
        capacity_assessments_id=capacity_assessments_id,
        attachment_name=nombre_archivo,
        path_document=str(ruta_archivo),
        db=db,
        documents_types_agreements_id=documents_types_agreements_id,
        observations=observaciones,
    )
    logger.info(
        f"Registro de archivo creado en BD para evaluación de capacidad {codigo_evaluacion_capacidad}: {nombre_archivo}"
    )

    return nombre_archivo


def obtener_nombre_archivo_evaluacion_capacidad(
    capacity_assessments_id: int, db: Session
) -> str | None:
    registro = AttachmentAgreementRepository.get_attachment_agreement_by_capacity_assessments_id(
        capacity_assessments_id, db
    )
    if registro:
        return registro.attachment_name
    return None


def obtener_path_document_evaluacion_capacidad(
    capacity_assessments_id: int, db: Session
) -> str | None:
    registro = AttachmentAgreementRepository.get_attachment_agreement_by_capacity_assessments_id(
        capacity_assessments_id, db
    )
    if registro:
        return registro.path_document
    return None


def listar_nombres_archivos_evaluacion_capacidad(
    capacity_assessments_id: int, db: Session
) -> list[Attachment_Agreement]:
    registros = AttachmentAgreementRepository.list_attachment_agreement_by_capacity_assessments_id(
        capacity_assessments_id, db
    )
    return [r.attachment_name for r in registros if r.attachment_name]


def actualizar_documento_evaluacion_capacidad(
    codigo_evaluacion_capacidad: str,
    capacity_assessments_id: int,
    id_documento: int,
    db: Session,
    attachment_name: str | None = None,
    base64_data: str | None = None,
    documents_types_agreements_id: int | None = None,
    observaciones: str | None = None,
    campos_enviados: set[str] | None = None,
    archivo: BinaryIO | None = None,
) -> Attachment_Agreement:
    campos_enviados = campos_enviados or set()

    # Buscar el documento a actualizar
    documento = (
        db.query(Attachment_Agreement)
        .filter(
            Attachment_Agreement.id == id_documento,
            Attachment_Agreement.capacity_assessments_id == capacity_assessments_id,
        )
        .first()
    )
    if documento is None:
        raise ValueError(f"Documento {id_documento} no encontrado para esta evaluación")

    # Actualizar tipo de documento
    if (
        "documents_types_agreements_id" in campos_enviados
        and documents_types_agreements_id is not None
    ):
        tipo_documento = (
            db.query(DocumentsTypesAgreements)
            .filter(DocumentsTypesAgreements.id == documents_types_agreements_id)
            .first()
        )
        if tipo_documento is None or not tipo_documento.code:
            raise ValueError(
                f"Tipo de documento no válido: {documents_types_agreements_id}"
            )
        documento.documents_types_agreements_id = documents_types_agreements_id

    # Actualizar observaciones
    if "observations" in campos_enviados:
        documento.observations = observaciones

    if base64_data or archivo is not None:
        archivo = _preparar_archivo(base64_data, attachment_name, archivo)

        # Usar la misma carpeta donde se guardó el documento original
        if documento.path_document:
            carpeta_evaluacion_capacidad = Path(documento.path_document).parent
        else:
            # Si el documento no tiene ruta guardada, se arma igual que al guardar
            codigo_sanitizado = _sanitizar_codigo_evaluacion(
                codigo_evaluacion_capacidad
            )
            carpeta_evaluacion_capacidad = ASSESSMENTS_DIR / codigo_sanitizado

        # Validar que la ruta resuelta no escape del directorio base (prevención path traversal)
        carpeta_resuelta = carpeta_evaluacion_capacidad.resolve()
        evaluacion_capacidad_resuelta = ASSESSMENTS_DIR.resolve()
        if not str(carpeta_resuelta).startswith(
            str(evaluacion_capacidad_resuelta) + os.sep
        ):
            raise ValueError("Ruta de destino inválida")

        # Crear carpeta si no existe
        carpeta_evaluacion_capacidad.mkdir(parents=True, exist_ok=True)

        fecha_hora = datetime.now().strftime("%Y%m%d%H%M")

        if not attachment_name:
            extension = ".pdf"
        else:
            _, extension = os.path.splitext(attachment_name)

        if extension.lower() not in ALLOWED_EXTENSIONS:
            raise ValueError(f"Extensión de archivo {extension} no permitida")

        tipo_documento = (
            db.query(DocumentsTypesAgreements)
            .filter(
                DocumentsTypesAgreements.id == documento.documents_types_agreements_id
            )
            .first()
        )
        if tipo_documento is None or not tipo_documento.code:
            raise ValueError("El documento no tiene un tipo de documento válido")

        prefijo = tipo_documento.code.strip().upper()

        nombre_archivo = f"{prefijo}_{fecha_hora}{extension.lower()}"
        ruta_archivo = carpeta_evaluacion_capacidad / nombre_archivo

        with ruta_archivo.open("wb") as destino:
            shutil.copyfileobj(archivo, destino, length=1024 * 1024)
        logger.info(f"Archivo reemplazado: {ruta_archivo}")

        documento.attachment_name = nombre_archivo
        documento.path_document = str(ruta_archivo)

    db.commit()
    db.refresh(documento)
    logger.info(
        f"Documento {id_documento} actualizado para evaluación {codigo_evaluacion_capacidad}"
    )

    return documento


def eliminar_documento_asociado(
    id_documento: int, capacity_assessments_id: int, db: Session
) -> ResponseRequest:
    try:
        print("id_documento", id_documento)
        print("capacity_assessments_id", capacity_assessments_id)

        documento = AttachmentAgreementRepository.get_attachment_agreement_by_id_and_capacity_assessments_id(
            id_documento, capacity_assessments_id, db
        )
        if not documento:
            raise Exception("documento no encontrado")

        print("documento", documento.attachment_name, documento.id)
        return documento

    except:
        print("Hola")


def obtener__archivo_por_id(
    id_documento: int, db: Session
) -> Attachment_Agreement | None:
    registro = AttachmentAgreementRepository.get_attachment_agreement_by_id(
        id_documento, db
    )
    if registro:
        return registro
    return None
