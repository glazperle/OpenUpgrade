from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nTwEdiEcpayWebsiteSaleMigration(TransactionCase):
    def test_carrier_fields(self):
        """
        The carrier fields moved to l10n_tw_edi_ecpay_sale, which is installed,
        and keep their values
        """
        self.assertEqual(
            self.env["ir.module.module"]._get("l10n_tw_edi_ecpay_sale").state,
            "installed",
        )
        order = self.env["sale.order"].search(
            [("client_order_ref", "=", "OU20 TW carrier")]
        )
        self.assertTrue(order, "test data missing")
        self.assertEqual(order.l10n_tw_edi_carrier_type, "3")
        self.assertEqual(order.l10n_tw_edi_carrier_number, "/ABC+123")
        self.assertEqual(order.l10n_tw_edi_love_code, "168001")
