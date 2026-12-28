from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class DashboardOpcion(BaseModel):
    id: int
    nombre: str


class DashboardFiltros(BaseModel):
    pilares: list[DashboardOpcion]
    actividades: list[DashboardOpcion]
    pids: list[DashboardOpcion]
    tipos: list[DashboardOpcion]


class DashboardEstado(BaseModel):
    id: int | None
    nombre: str
    color: str | None
    cantidad: int


class DashboardAcuerdo(BaseModel):
    id: int
    guid: str | None
    codigo: str | None
    nombre: str | None
    tipo: str | None
    estado: str | None
    color: str | None
    valor: Decimal | None
    ejecutado: Decimal | None
    moneda: str
    avance_presupuesto: Decimal | None
    avance_tiempo: Decimal | None
    inicio: date | None
    fin: date | None
    dias_restantes: int | None
    por_expirar: bool


class DashboardDesembolso(BaseModel):
    id: int
    acuerdo_id: int
    acuerdo: str | None
    codigo: str | None
    numero: int | None
    fecha: date
    valor: Decimal | None
    moneda: str
    estado: str | None
    dias_restantes: int


class DashboardAcuerdos(BaseModel):
    fecha_corte: date
    filtros: DashboardFiltros
    total_acuerdos: int
    valor_cop: Decimal
    valor_usd: Decimal
    ejecutado_cop: Decimal
    ejecutado_usd: Decimal
    avance_presupuesto: Decimal | None
    avance_tiempo: Decimal | None
    por_expirar: int
    estados: list[DashboardEstado]
    acuerdos: list[DashboardAcuerdo]
    proximos_desembolsos: list[DashboardDesembolso]
