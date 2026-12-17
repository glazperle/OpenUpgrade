from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosOnlinePaymentMigration(TransactionCase):
    def test_online_payment_method_type(self):
        """
        Test that the online payment method of v19 is of type online, and that the
        other methods don't become online
        """
        methods = self.env["pos.payment.method"].with_context(active_test=False)
        online = methods.search([("name", "=", "OU20 pos_online_payment online")])
        other = methods.search(
            [("name", "=", "OU20 pos_online_payment customer account")]
        )
        self.assertEqual(online.type, "online")
        self.assertTrue(other)
        self.assertNotEqual(other.type, "online")
