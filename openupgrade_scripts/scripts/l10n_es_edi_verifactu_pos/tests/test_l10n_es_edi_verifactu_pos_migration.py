from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nEsEdiVerifactuPosMigration(TransactionCase):
    def test_refund_reason(self):
        """The refund reason of the order is its invoice type"""
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter WHERE key = %s",
            ("ou20.l10n_es_edi_verifactu_pos.order",),
        )
        row = self.env.cr.fetchone()
        self.assertTrue(row, "test data missing")
        order = self.env["pos.order"].browse(int(row[0]))
        self.assertEqual(order.l10n_es_invoice_type, "R5")
