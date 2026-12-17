from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestProjectMrpAccountMigration(TransactionCase):
    def test_analytic_costs(self):
        """Manufacturing operation types book analytic costs, as in v19"""
        picking_types = (
            self.env["stock.picking.type"]
            .with_context(active_test=False)
            .search([("code", "=", "mrp_operation")])
        )
        self.assertIn("OU20 manufacturing", picking_types.mapped("name"))
        self.assertTrue(all(picking_types.mapped("analytic_costs")))
