from decimal import Decimal

from sqlalchemy.orm import Session

from dto.FuentesDTO import AporteFpnBase, AporteFpnCreate
from entity.agreement_implementer import AgreementImplementer
from repository import FuentesRepository


def obtener_aportes(id_estudio: int, db: Session) -> list[AporteFpnBase]:
    return [
        AporteFpnBase(
            id=registro.id, adquisition_id=registro.adquisition_id,
            pid_id=registro.pid_id, activity_id=registro.activity_id,
            complementary_value=registro.complementary_value,
            pid_name=pid, pillar_name=pilar, activity_code=codigo,
            activity_description=descripcion, detail=detalle,
        )
        for registro, pid, pilar, codigo, descripcion, detalle
        in FuentesRepository.listar_aportes(id_estudio, db)
    ]


def guardar_aportes(id_estudio: int, aportes: list[AporteFpnCreate], db: Session) -> None:
    actuales = {row[0].adquisition_id: row[0] for row in FuentesRepository.listar_aportes(id_estudio, db)}
    registros = []
    ids = set()
    for aporte in aportes:
        if aporte.adquisition_id in ids:
            raise ValueError('No puede repetir una adquisición en los aportes FPN')
        ids.add(aporte.adquisition_id)
        anterior = actuales.get(aporte.adquisition_id)
        sin_cambios = anterior is not None and all(
            getattr(anterior, field) == getattr(aporte, field)
            for field in ('pid_id', 'activity_id', 'complementary_value')
        )
        if not sin_cambios:
            adquisicion = FuentesRepository.obtener_adquisicion_fpn(aporte.adquisition_id, db)
            if not adquisicion:
                raise ValueError('La adquisición seleccionada no está disponible para aportes FPN')
            if (adquisicion.pid_id, adquisicion.activity_id) != (aporte.pid_id, aporte.activity_id):
                raise ValueError('El PID y la actividad no corresponden a la adquisición')
            if aporte.complementary_value > Decimal(adquisicion.appropriate_pending or 0):
                raise ValueError('El aporte FPN no puede superar el valor por apropiar')
        registro = anterior if anterior is not None else AgreementImplementer(
            agreement_id=None, implementer_id=96, is_leading=None, label=None,
            id_previous_studies=id_estudio, is_temporary=True,
        )
        for field, value in aporte.model_dump().items():
            setattr(registro, field, value)
        registros.append(registro)
    FuentesRepository.guardar_aportes(
        registros, [row for key, row in actuales.items() if key not in ids], db,
    )
