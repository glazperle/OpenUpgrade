from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPosAdyenMigration(TransactionCase):
    def test_payment_method(self):
        """
        Test that the Adyen payment method keeps its terminal and the merchant
        account of the merged pos_restaurant_adyen
        """
        method = self.env["pos.payment.method"].search(
            [("name", "=", "OU20 pos_adyen")]
        )
        self.assertEqual(method.adyen_terminal_identifier, "P400Plus-OU20000001")
        self.assertEqual(method.adyen_merchant_account, "OU20MerchantPOS")
        self.assertFalse(
            self.env["ir.module.module"].search(
                [("name", "in", ("pos_restaurant_adyen", "pos_self_order_adyen"))]
            )
        )
        self.assertEqual(
            self.env.ref(
                "pos_adyen.field_pos_payment_method__adyen_merchant_account"
            ).name,
            "adyen_merchant_account",
        )
