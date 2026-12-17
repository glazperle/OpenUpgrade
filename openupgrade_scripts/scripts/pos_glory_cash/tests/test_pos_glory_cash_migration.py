from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosGloryCashMigration(TransactionCase):
    def test_cash_machine(self):
        """
        Test that the Glory payment method of v19 uses the cash machine
        integration with the provider glory
        """
        method = self.env["pos.payment.method"].search(
            [("name", "=", "OU20 pos_glory_cash")]
        )
        self.assertEqual(method.payment_method_type, "cash_machine")
        self.assertEqual(method.payment_provider, "glory")
