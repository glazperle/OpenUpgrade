from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestStockDropshippingMigration(TransactionCase):
    def _lot(self, name):
        lot = self.env["stock.lot"].search([("name", "=", name)])
        self.assertEqual(len(lot), 1, f"test data {name} missing")
        return lot

    def test_lot_partner_ids(self):
        """
        Test that a dropshipped lot gets the dropship address of the purchase
        order, else the delivery address of the sale order, and not the vendor
        """
        self.assertEqual(
            self._lot("OU20-DROPSHIP-1").partner_ids.mapped("name"),
            ["OU20 dropship purchase address"],
        )
        self.assertEqual(
            self._lot("OU20-DROPSHIP-2").partner_ids.mapped("name"),
            ["OU20 dropship delivery 2"],
        )

    def test_lot_partner_ids_outgoing_dropship(self):
        """
        Test that the lot of a dropship with the outgoing operation type gets the
        delivery address of the sale order, and not the partner of the transfer
        (which the post-migration of stock would add without stock_dropshipping)
        """
        self.assertEqual(
            self._lot("OU20-DROPSHIP-3").partner_ids.mapped("name"),
            ["OU20 dropship delivery 3"],
        )
