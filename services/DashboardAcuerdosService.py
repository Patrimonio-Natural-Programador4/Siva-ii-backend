from datetime import date, timedelta
from decimal import Decimal
from typing import Mapping

from sqlalchemy.orm import Session

from dto.DashboardAcuerdosDTO import DashboardAcuerdos
from repository import DashboardAcuerdosRepository as repository


def _decimal(valor):
    return Decimal(str(valor)) if valor is not None else None


def _porcentaje(ejecutado, valor):
    if ejecutado is None or valor is None or valor <= 0:
        return None
    return (ejecutado * 100 / valor).quantize(Decimal("0.01"))


def _promedio(valores):
    disponibles = [valor for valor in valores if valor is not None]
    return (sum(disponibles) / len(disponibles)).quantize(Decimal("0.01")) if disponibles else None


def _fin(fila):
    return fila["final_date"] or fila["finish_date"]


def _inicio(fila):
    return (fila["signature_date"] or fila["signature_fpn"] or fila["signature_ei"]
            or fila["request_date"])


def _avance_tiempo(inicio, fin, hoy):
    if not inicio or not fin or fin <= inicio:
        return None
    transcurrido = (min(hoy, fin) - inicio).days
    return (Decimal(max(0, transcurrido)) * 100 / (fin - inicio).days).quantize(Decimal("0.01"))


def _pendiente(desembolso, hoy):
    if not desembolso["scheduled_date"] or desembolso["disbursement_date"]:
        return False
    estado = (desembolso["estado"] or "").strip().lower()
    return (desembolso["scheduled_date"] >= hoy
            and estado not in {"pagado", "desembolsado", "ejecutado", "cancelado", "anulado", "rechazado"})


def _acuerdo(fila: Mapping, hoy):
    valor = _decimal(fila["value"]) if fila["value"] is not None else _decimal(fila["total_value"])
    ejecutado = _decimal(fila["executed_value"])
    avance = _decimal(fila["financial_progress"])
    if avance is None or (avance == 0 and ejecutado):
        avance = _porcentaje(ejecutado, valor)
    if avance is None:
        avance = _decimal(fila["financial_progress"])
    inicio, fin = _inicio(fila), _fin(fila)
    return {
        "id": fila["id"], "guid": str(fila["guid"]) if fila["guid"] else None,
        "codigo": fila["code"], "nombre": fila["name"], "tipo": fila["tipo"],
        "estado": fila["estado"], "color": fila["color"], "valor": valor, "ejecutado": ejecutado,
        "moneda": "USD" if fila["is_currency_usd"] else "COP",
        "avance_presupuesto": avance, "avance_tiempo": _avance_tiempo(inicio, fin, hoy),
        "inicio": inicio, "fin": fin, "dias_restantes": (fin - hoy).days if fin else None,
        "por_expirar": _por_expirar(fila["estado"], fin, hoy),
    }


def _por_expirar(estado, fin, hoy):
    return (fin is not None and hoy <= fin <= hoy + timedelta(days=30)
            and (estado or "").strip().lower() not in
            {"liquidado", "finalizado", "terminado", "cerrado", "cancelado", "anulado"})


def obtener(db: Session, pilar_id=None, actividad_id=None, pid_id=None, tipo_id=None, hoy=None):
    hoy = hoy or date.today()
    filas = repository.acuerdos(db, pilar_id, actividad_id, pid_id, tipo_id)
    acuerdos = [_acuerdo(fila, hoy) for fila in filas]
    ids = {acuerdo["id"] for acuerdo in acuerdos}
    por_id = {acuerdo["id"]: acuerdo for acuerdo in acuerdos}
    estados = {}
    for fila in filas:
        id_estado = fila["estado_id"]
        if id_estado not in estados:
            estados[id_estado] = {
                "id": id_estado, "nombre": fila["estado"] or "Sin estado",
                "color": fila["color"], "cantidad": 0,
            }
        estados[id_estado]["cantidad"] += 1
    desembolsos = repository.desembolsos(db, list(ids))
    relaciones = repository.acuerdos_desembolso(db, [
        fila["id"] for fila in desembolsos
        if fila["agreement_id"] not in ids
    ])
    proximos = []
    for fila in desembolsos:
        if not _pendiente(fila, hoy):
            continue
        acuerdo_ids = ([fila["agreement_id"]] if fila["agreement_id"] in ids else
                       [id_acuerdo for id_acuerdo in relaciones.get(fila["id"], []) if id_acuerdo in ids])
        for acuerdo_id in acuerdo_ids:
            acuerdo = por_id[acuerdo_id]
            proximos.append({
                "id": fila["id"], "acuerdo_id": acuerdo_id, "acuerdo": acuerdo["nombre"],
                "codigo": acuerdo["codigo"], "numero": fila["number_disbursement"],
                "fecha": fila["scheduled_date"], "valor": _decimal(fila["value"]),
                "moneda": acuerdo["moneda"],
                "estado": fila["estado"], "dias_restantes": (fila["scheduled_date"] - hoy).days,
            })
    valor_cop = sum((a["valor"] for a in acuerdos if a["moneda"] == "COP" and a["valor"] is not None), Decimal(0))
    valor_usd = sum((a["valor"] for a in acuerdos if a["moneda"] == "USD" and a["valor"] is not None), Decimal(0))
    ejecutado_cop = sum((a["ejecutado"] for a in acuerdos if a["moneda"] == "COP" and a["ejecutado"] is not None), Decimal(0))
    ejecutado_usd = sum((a["ejecutado"] for a in acuerdos if a["moneda"] == "USD" and a["ejecutado"] is not None), Decimal(0))
    avance_presupuesto = None
    if valor_cop and valor_usd:
        avance_presupuesto = _promedio(a["avance_presupuesto"] for a in acuerdos)
    elif valor_cop or valor_usd:
        moneda = "COP" if valor_cop else "USD"
        comparables = [a for a in acuerdos if a["moneda"] == moneda and a["valor"] is not None
                       and a["valor"] > 0 and a["ejecutado"] is not None]
        if comparables:
            valor = sum((a["valor"] for a in comparables), Decimal(0))
            ejecutado = sum((a["ejecutado"] for a in comparables), Decimal(0))
            avance_presupuesto = _porcentaje(ejecutado, valor)
    if avance_presupuesto is None:
        avance_presupuesto = _promedio(a["avance_presupuesto"] for a in acuerdos)
    return DashboardAcuerdos(
        fecha_corte=hoy, filtros=repository.filtros(db), total_acuerdos=len(acuerdos),
        valor_cop=valor_cop, valor_usd=valor_usd,
        ejecutado_cop=ejecutado_cop, ejecutado_usd=ejecutado_usd,
        avance_presupuesto=avance_presupuesto,
        avance_tiempo=_promedio(a["avance_tiempo"] for a in acuerdos),
        por_expirar=sum(a["por_expirar"] for a in acuerdos),
        estados=sorted(estados.values(), key=lambda e: e["nombre"]),
        acuerdos=acuerdos, proximos_desembolsos=proximos,
    )
