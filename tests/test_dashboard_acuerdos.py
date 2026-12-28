import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import patch
from unittest.mock import MagicMock

from sqlalchemy.dialects import postgresql

from api import AgreementsController
from repository.DashboardAcuerdosRepository import acuerdos as consultar_acuerdos, desembolsos as consultar_desembolsos
from services import DashboardAcuerdosService as service


def acuerdo(id, **cambios):
    fila = dict(id=id, guid=None, code=f'A{id}', name=f'Acuerdo {id}', value=100,
                total_value=None, executed_value=25, financial_progress=None, is_currency_usd=False,
                signature_date=date(2026, 1, 1), signature_fpn=None, signature_ei=None,
                request_date=None, finish_date=date(2026, 1, 31), final_date=None,
                time_limit=None, tipo='Convenio', estado='En ejecución', estado_id=1, color='blue')
    fila.update(cambios)
    return fila


def desembolso(id, acuerdo_id, fecha, **cambios):
    fila = dict(id=id, agreement_id=acuerdo_id, number_disbursement=1, scheduled_date=fecha,
                value=Decimal('10'), disbursement_date=None, estado='Pendiente')
    fila.update(cambios)
    return fila


class DashboardAcuerdosTests(unittest.TestCase):
    def setUp(self):
        self.acuerdos = patch.object(service.repository, 'acuerdos').start()
        self.filtros = patch.object(service.repository, 'filtros').start()
        self.desembolsos = patch.object(service.repository, 'desembolsos').start()
        self.relaciones = patch.object(service.repository, 'acuerdos_desembolso').start()
        self.addCleanup(patch.stopall)
        self.filtros.return_value = dict(pilares=[], actividades=[], pids=[], tipos=[])
        self.desembolsos.return_value = []
        self.relaciones.return_value = {}

    def test_vencimientos_fechas_y_avances(self):
        hoy = date(2026, 1, 16)
        self.acuerdos.return_value = [
            acuerdo(1, finish_date=hoy),
            acuerdo(2, final_date=date(2026, 2, 15), finish_date=hoy),
            acuerdo(3, finish_date=date(2026, 2, 16)),
            acuerdo(4, finish_date=hoy, estado='Liquidado', estado_id=2),
            acuerdo(5, finish_date=None, signature_date=None, value=None, executed_value=None),
        ]
        resultado = service.obtener(None, hoy=hoy)
        self.assertEqual(resultado.por_expirar, 2)
        self.assertEqual([a.por_expirar for a in resultado.acuerdos], [True, True, False, False, False])
        self.assertEqual(resultado.acuerdos[0].avance_tiempo, Decimal('100.00'))
        self.assertEqual(resultado.acuerdos[1].avance_tiempo, Decimal('33.33'))
        self.assertIsNone(resultado.acuerdos[4].avance_tiempo)
        self.assertEqual(resultado.avance_presupuesto, Decimal('25.00'))
        self.assertEqual(resultado.valor_cop, Decimal('400'))
        self.assertEqual([e.cantidad for e in resultado.estados], [4, 1])

    def test_desembolsos_pendientes_y_relacion_por_productos(self):
        hoy = date(2026, 1, 16)
        self.acuerdos.return_value = [acuerdo(1)]
        self.desembolsos.return_value = [
            desembolso(1, 1, hoy), desembolso(2, 1, date(2026, 1, 15)),
            desembolso(3, 1, hoy, disbursement_date=hoy),
            desembolso(4, 1, hoy, estado='Pagado'),
            desembolso(5, None, date(2026, 1, 17)),
            desembolso(6, None, date(2026, 1, 18)),
        ]
        self.relaciones.return_value = {5: [1], 6: [2]}
        resultado = service.obtener(None, pilar_id=2, actividad_id=3, pid_id=4, tipo_id=5, hoy=hoy)
        self.acuerdos.assert_called_once_with(None, 2, 3, 4, 5)
        self.assertEqual([d.id for d in resultado.proximos_desembolsos], [1, 5])

    def test_sin_acuerdos(self):
        self.acuerdos.return_value = []
        resultado = service.obtener(None, hoy=date(2026, 1, 16))
        self.assertEqual(resultado.total_acuerdos, 0)
        self.assertEqual(resultado.valor_cop, 0)
        self.assertIsNone(resultado.avance_tiempo)
        self.assertIsNone(resultado.avance_presupuesto)
        self.assertEqual(resultado.proximos_desembolsos, [])

    def test_monedas_no_se_mezclan(self):
        self.acuerdos.return_value = [acuerdo(1), acuerdo(2, is_currency_usd=True, value=10, executed_value=5)]
        resultado = service.obtener(None, hoy=date(2026, 1, 16))
        self.assertEqual(resultado.valor_cop, Decimal('100'))
        self.assertEqual(resultado.valor_usd, Decimal('10'))
        self.assertEqual(resultado.avance_presupuesto, Decimal('37.50'))

    def test_consultas_postgresql_conservan_filtros_y_no_multiplican_acuerdos(self):
        self.assertIn('/agreements/dashboard', [ruta.path for ruta in AgreementsController.router.routes])
        db = MagicMock()
        db.execute.return_value.all.return_value = []
        consultar_acuerdos(db, 2, 3, 4, 5)
        consulta = str(db.execute.call_args.args[0].compile(dialect=postgresql.dialect()))
        self.assertIn('agreements.pillar_id =', consulta)
        self.assertIn('agreements.agreement_type_id =', consulta)
        self.assertIn('acquisitions.activity_id =', consulta)
        self.assertIn('capacity_assessments.pid_id =', consulta)
        self.assertIn('acquisitions.pid_id =', consulta)
        self.assertIn('EXISTS', consulta)
        consultar_desembolsos(db, [1])
        consulta = str(db.execute.call_args.args[0].compile(dialect=postgresql.dialect()))
        self.assertIn('disbursement_products', consulta)
        self.assertIn('disbursement.agreement_id IN', consulta)


if __name__ == '__main__':
    unittest.main()
