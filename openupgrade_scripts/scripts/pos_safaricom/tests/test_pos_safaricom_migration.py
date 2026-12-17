from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosSafaricomMigration(TransactionCase):
    def test_till_number(self):
        """
        Test that the till number of the v19 short code is the till number of the
        payment method, used as identifier like in v19 outside the test mode
        """
        method = self.env["pos.payment.method"].search(
            [("name", "=", "OU20 pos_safaricom")]
        )
        self.assertEqual(method.safaricom_till_number, "600000")
        self.assertEqual(method.safaricom_identifier_type, "till")
        self.assertEqual(method._get_business_shortcode(), "174379")

    def test_test_mode(self):
        """
        Test that a method in test mode keeps the paybill transactions of v19, with
        the number of the v19 short code
        """
        method = self.env["pos.payment.method"].search(
            [("name", "=", "OU20 pos_safaricom test mode")]
        )
        self.assertEqual(method.safaricom_identifier_type, "paybill")
        self.assertEqual(method.safaricom_paybill_number, "600001")
