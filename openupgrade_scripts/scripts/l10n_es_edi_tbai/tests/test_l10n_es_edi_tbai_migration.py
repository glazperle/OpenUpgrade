from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nEsEdiTbaiMigration(TransactionCase):
    def test_refund_reason(self):
        """The TicketBAI refund reason is the invoice type of the refund"""
        refund = self.env["account.move"].search(
            [("ref", "=", "OU20 ES TicketBAI refund")]
        )
        self.assertTrue(refund, "test data missing")
        self.assertEqual(refund.l10n_es_invoice_type, "R2")
