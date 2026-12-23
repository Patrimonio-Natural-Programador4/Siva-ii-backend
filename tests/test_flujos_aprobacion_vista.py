import unittest

from sqlalchemy import Column, MetaData, Table, create_engine, text
from sqlalchemy.orm import Session

from entity.vw_approval_flows import VWApprovalFlows
from services import FlujosAprobacionService as service


class ObtenerFlujosAprobacionPorCategoriaTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        self.addCleanup(self.engine.dispose)
        self.connection = self.engine.connect()
        self.addCleanup(self.connection.close)
        self.db = Session(bind=self.connection)
        self.addCleanup(self.db.close)

        columnas = VWApprovalFlows.__table__.columns
        self.datos = Table(
            "approval_flow_view_rows", MetaData(),
            *(Column(columna.name, columna.type) for columna in columnas if columna.name != "unique_id"),
        )
        self.datos.create(self.connection)
        columnas_vista = ", ".join(columna.name for columna in columnas if columna.name != "unique_id")
        self.connection.exec_driver_sql(
            "CREATE VIEW vw_approval_flows AS SELECT "
            "row_number() OVER (PARTITION BY approval_flow_id ORDER BY step_id, user_id) AS unique_id, "
            f"{columnas_vista} FROM approval_flow_view_rows"
        )

        filas = []
        for flujo, cantidad in enumerate((5, 5, 5, 5, 5, 3, 3), start=1):
            for paso in range(1, cantidad + 1):
                filas.append({
                    "approval_flow_id": flujo,
                    "step_id": flujo * 10 + paso,
                    "user_id": 117,
                    "category_id": 5,
                    "flow_active": True,
                    "user_role_active": True,
                    "step_active": True,
                    "role_active": True,
                    "step_order": 1,
                })
        self.connection.execute(self.datos.insert(), filas)

    def test_conserva_todas_las_filas_con_unique_id_repetido_entre_flujos(self):
        sql = text(
            "SELECT unique_id, approval_flow_id, step_id FROM vw_approval_flows "
            "WHERE category_id = 5 AND flow_active = true AND user_id = 117 "
            "AND user_role_active = true AND step_active = true "
            "AND role_active = true AND step_order = 1"
        )
        filas_db = self.connection.execute(sql).all()
        self.assertEqual(len(filas_db), 31)
        self.assertEqual(len({fila.unique_id for fila in filas_db}), 5)

        flujos = service.obtener_flujo_aprobacion_x_categoria(5, 117, self.db)

        self.assertEqual(len(flujos), 31)
        self.assertCountEqual(
            [(flujo.unique_id, flujo.approval_flow_id, flujo.step_id) for flujo in flujos],
            [tuple(fila) for fila in filas_db],
        )

    def test_filtra_por_categoria_y_usuario_sin_reutilizar_filas_de_otra_consulta(self):
        self.connection.execute(self.datos.insert(), {
            "approval_flow_id": 8,
            "step_id": 80,
            "user_id": 118,
            "category_id": 5,
            "flow_active": True,
            "user_role_active": True,
            "step_active": True,
            "role_active": True,
            "step_order": 1,
        })

        self.assertEqual(len(service.obtener_flujo_aprobacion_x_categoria(5, 117, self.db)), 31)
        otros = service.obtener_flujo_aprobacion_x_categoria(5, 118, self.db)
        self.assertEqual([(flujo.approval_flow_id, flujo.step_id) for flujo in otros], [(8, 80)])
        self.assertEqual(service.obtener_flujo_aprobacion_x_categoria(6, 117, self.db), [])


if __name__ == "__main__":
    unittest.main()
