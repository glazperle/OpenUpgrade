from odoo.tests import TransactionCase, tagged

from odoo.addons.openupgrade_framework import openupgrade_test


# the end-migration runs after the at_install tests
@tagged("-at_install", "post_install")
@openupgrade_test
class TestL10nHuEdiMigration(TransactionCase):
    def test_cash_rounding(self):
        """The invoices use the rounding method of their root company"""
        moves = self.env["account.move"].search(
            [("ref", "in", ("OU20 HU rounding", "OU20 HU branch"))]
        )
        self.assertEqual(len(moves), 2, "test data missing")
        for move in moves:
            root = move.company_id.root_id
            rounding = self.env.ref(
                f"account.{root.id}_cash_rounding_1_huf", raise_if_not_found=False
            )
            self.assertTrue(rounding, move.ref)
            self.assertEqual(move.invoice_cash_rounding_id, rounding, move.ref)
        self.assertFalse(
            self.env.ref("l10n_hu_edi.cash_rounding_1_huf", raise_if_not_found=False)
        )
