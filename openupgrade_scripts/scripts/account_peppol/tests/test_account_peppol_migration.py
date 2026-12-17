from unittest import SkipTest

from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestAccountPeppolMigration(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not cls.env["account.move"].search([("ref", "=like", "OU20 peppol %")]):
            raise SkipTest("account_peppol was installed during the migration")

    def test_skipped_state(self):
        """Test that the removed state 'skipped' becomes 'error', others stay"""
        Move = self.env["account.move"]
        skipped = Move.search([("ref", "=", "OU20 peppol skipped")])
        queued = Move.search([("ref", "=", "OU20 peppol to_send")])
        self.assertEqual(skipped.peppol_move_state, "error")
        self.assertEqual(queued.peppol_move_state, "to_send")
