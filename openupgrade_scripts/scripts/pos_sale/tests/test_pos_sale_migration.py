from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosSaleMigration(TransactionCase):
    def test_default_products(self):
        """
        Test that configurations keep their down payment product, get the standard
        one if they had none, and get the standard product for lines without one
        """
        configs = self.env["pos.config"].search([("name", "=like", "OU20 pos_sale %")])
        own = configs.filtered(lambda config: config.name == "OU20 pos_sale own")
        empty = configs - own
        self.assertEqual(own.down_payment_product_id.name, "OU20 pos_sale down payment")
        self.assertEqual(
            empty.down_payment_product_id,
            self.env.ref("pos_sale.default_downpayment_product"),
        )
        self.env.cr.execute(
            """
            SELECT COUNT(*) FROM pos_config
            WHERE down_payment_product_id IS NULL OR default_product_id IS NULL
            """
        )
        self.assertEqual(self.env.cr.fetchone()[0], 0)
        self.assertEqual(
            configs.default_product_id,
            self.env.ref("pos_sale.default_sol_product"),
        )
