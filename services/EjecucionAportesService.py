from sqlalchemy.orm import Session

from dto.AportesEiDTO import AporteEiCreate
from dto.EjecucionAportesDTO import EjecucionAporte, ValorEjecucion
from dto.FuentesDTO import AporteFpnCreate
from entity.agreement_implementer_execution import AgreementImplementerExecution
from repository import EjecucionAportesRepository
from services import AportesEiService, FuentesService


def obtener(id_estudio: int, db: Session) -> list[EjecucionAporte]:
    filas = {}
    for registro, adquisicion in EjecucionAportesRepository.listar(id_estudio, db):
        if adquisicion is None:
            raise ValueError('Hay ejecuciones sin aporte FPN de origen. Debe asociarlas antes de editar el estudio.')
        if adquisicion not in filas:
            filas[adquisicion] = EjecucionAporte(adquisition_id=adquisicion, valores=[])
        filas[adquisicion].valores.append(ValorEjecucion(
            implementer_id=registro.id_implementer, value=registro.value,
        ))
    return list(filas.values())


def validar(
    ejecuciones: list[EjecucionAporte], fpn: list[AporteFpnCreate], ei: list[AporteEiCreate],
) -> None:
    fuentes = {aporte.adquisition_id: aporte for aporte in fpn}
    if len(fuentes) != len(fpn):
        raise ValueError('No puede repetir una adquisición en los aportes FPN')
    filas = {fila.adquisition_id: fila for fila in ejecuciones}
    if len(filas) != len(ejecuciones) or filas.keys() != fuentes.keys():
        raise ValueError('Debe distribuir la ejecución de cada aporte FPN, sin repetir ni agregar filas')
    permitidas = {96, *(aporte.implementer_id for aporte in ei)}
    for fila in ejecuciones:
        entidades = [valor.implementer_id for valor in fila.valores]
        if len(set(entidades)) != len(entidades) or not set(entidades).issubset(permitidas):
            raise ValueError('La ejecución contiene entidades no seleccionadas o repetidas')
        if sum(valor.value for valor in fila.valores) != fuentes[fila.adquisition_id].complementary_value:
            raise ValueError(f'La ejecución de la adquisición {fila.adquisition_id} debe ser igual a su aporte FPN')


def guardar_seccion(
    id_estudio: int, fpn: list[AporteFpnCreate] | None, ei: list[AporteEiCreate] | None,
    ejecuciones: list[EjecucionAporte] | None, db: Session,
) -> None:
    """Valida antes de modificar fuentes y confirma junto al estudio previo."""
    if fpn is None and ei is None and ejecuciones is None:
        return
    actuales = obtener(id_estudio, db)
    distribucion = ejecuciones if ejecuciones is not None else (actuales or None)
    if distribucion is not None:
        validar(
            distribucion,
            fpn if fpn is not None else FuentesService.obtener_aportes(id_estudio, db),
            ei if ei is not None else AportesEiService.obtener(id_estudio, db),
        )
    # Eliminar primero evita referencias a fuentes retiradas durante la misma transaccion.
    if actuales:
        EjecucionAportesRepository.reemplazar(id_estudio, [], db)
    if fpn is not None:
        FuentesService.guardar_aportes(id_estudio, fpn, db)
    if ei is not None:
        AportesEiService.guardar(id_estudio, ei, db)
    if distribucion is not None:
        fuentes = {aporte.adquisition_id: aporte for aporte in FuentesService.obtener_aportes(id_estudio, db)}
        registros = [
            AgreementImplementerExecution(
                id_agreetment=None, id_previous_studies=id_estudio,
                id_agreement_implementer=fuentes[fila.adquisition_id].id,
                id_pid=fuentes[fila.adquisition_id].pid_id,
                id_activity=fuentes[fila.adquisition_id].activity_id,
                id_implementer=valor.implementer_id, value=valor.value,
            )
            for fila in distribucion for valor in fila.valores
        ]
        EjecucionAportesRepository.reemplazar(id_estudio, registros, db)
