from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosStockMigration(TransactionCase):
    def test_moved_fields(self):
        """
        Test that the fields moved from point_of_sale are defined by pos_stock
        only
        """
        self.env.cr.execute(
            """
            SELECT imd.module, imf.model, imf.name
            FROM ir_model_data imd
            JOIN ir_model_fields imf ON imf.id = imd.res_id
            WHERE imd.model = 'ir.model.fields'
            AND (imf.model, imf.name) IN %s
            """,
            (
                (
                    ("pos.config", "picking_type_id"),
                    ("pos.config", "ship_later"),
                    ("pos.order", "picking_ids"),
                    ("pos.order.line", "pack_lot_ids"),
                    ("pos.pack.operation.lot", "lot_name"),
                    ("pos.session", "update_stock_at_closing"),
                ),
            ),
        )
        rows = self.env.cr.fetchall()
        self.assertEqual(len(rows), 6)
        self.assertEqual({module for module, _model, _name in rows}, {"pos_stock"})
        self.assertEqual(
            self.env.ref("pos_stock.model_pos_pack_operation_lot").model,
            "pos.pack.operation.lot",
        )

    def test_values_kept(self):
        """
        Test that the configuration and the lots of order lines keep their values
        """
        config = self.env["pos.config"].search([("name", "=", "OU20 pos_stock")])
        self.assertTrue(config.ship_later)
        self.assertTrue(config.picking_type_id)
        lot = self.env["pos.pack.operation.lot"].search(
            [("lot_name", "=", "OU20-LOT-1")]
        )
        self.assertEqual(lot.pos_order_line_id.order_id.config_id, config)
