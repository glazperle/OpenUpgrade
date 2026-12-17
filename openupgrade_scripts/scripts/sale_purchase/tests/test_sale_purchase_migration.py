from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestSalePurchaseMigration(TransactionCase):
    def _template(self, name):
        return self.env["product.template"].search([("name", "=", name)])

    def test_service_tracking_subcontract(self):
        """Services bought on sale are subcontracted and purchasable"""
        for name in (
            "OU20 subcontracted service",
            "OU20 subcontracted, not purchased",
            "OU20 subcontracted elsewhere",
        ):
            template = self._template(name)
            self.assertEqual(template.service_tracking, "subcontract", name)
            self.assertTrue(template.purchase_ok, name)
        self.assertEqual(
            self._template("OU20 not subcontracted").service_tracking, "no"
        )

    def test_no_vendor(self):
        """A service without vendor isn't subcontracted, it can still be edited"""
        template = self._template("OU20 subcontracted, no vendor")
        self.assertEqual(template.service_tracking, "no")
        template.list_price = 42

    def test_other_service_tracking_kept(self):
        """A service with another tracking keeps it"""
        template = self._template("OU20 subcontracted repair")
        if not template:
            self.skipTest("repair not installed")
        self.assertEqual(template.service_tracking, "repair")
