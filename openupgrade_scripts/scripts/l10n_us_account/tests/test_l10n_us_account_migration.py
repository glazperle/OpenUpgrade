from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nUsAccountMigration(TransactionCase):
    def test_intermediary_bank(self):
        """The BIC of the intermediary bank of the bank is on the account"""
        account = self.env["res.partner.bank"].search(
            [("account_number", "=", "OU20US0001")]
        )
        self.assertTrue(account, "test data missing")
        self.assertEqual(account.intermediary_bank_bic, "OUIBUS33")
