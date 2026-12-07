from decimal import Decimal

from sqlalchemy.orm import Session

from dto.FuentesDTO import AporteFpnBase, AporteFpnCreate
from entity.agreement_implementer import AgreementImplementer
from repository import FuentesRepository


def guardar_aportes(id_estudio: int, aportes: list[AporteFpnCreate], db: Session) -> None:
    """Guarda los aportes sin confirmar la transaccion del estudio previo."""
    registros = []
    adquisiciones = set()
    for aporte in aportes:
        if aporte.adquisition_id in adquisiciones:
            raise ValueError('No puede repetir una adquisición en los aportes FPN')
        adquisiciones.add(aporte.adquisition_id)
        adquisicion = FuentesRepository.obtener_adquisicion_fpn(aporte.adquisition_id, db)
        if not adquisicion:
            raise ValueError('La adquisición seleccionada no está disponible para aportes FPN')
        if adquisicion.pid_id != aporte.pid_id or adquisicion.activity_id != aporte.activity_id:
            raise ValueError('El PID y la actividad no corresponden a la adquisición seleccionada')
        if aporte.complementary_value > Decimal(adquisicion.appropriate_pending or 0):
            raise ValueError('El aporte FPN no puede superar el valor por apropiar de la adquisición')
        registros.append(AgreementImplementer(
            agreement_id=None,
            implementer_id=96,
            is_leading=None,
            label=None,
            complementary_value=aporte.complementary_value,
            id_previous_studies=id_estudio,
            pid_id=aporte.pid_id,
            activity_id=aporte.activity_id,
            adquisition_id=aporte.adquisition_id,
            is_temporary=True,
        ))
    FuentesRepository.reemplazar_aportes(id_estudio, registros, db)


def obtener_aportes(id_estudio: int, db: Session) -> list[AporteFpnBase]:
    return [
        AporteFpnBase(
            id=registro.id,
            adquisition_id=registro.adquisition_id,
            pid_id=registro.pid_id,
            activity_id=registro.activity_id,
            complementary_value=registro.complementary_value,
            pid_name=pid_name,
            pillar_name=pillar_name,
            activity_code=activity_code,
            activity_description=activity_description,
            detail=detail,
        )
        for registro, pid_name, pillar_name, activity_code, activity_description, detail
        in FuentesRepository.listar_aportes(id_estudio, db)
    ]
