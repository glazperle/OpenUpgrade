from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nLatamCheckMigration(TransactionCase):
    def test_bank_account(self):
        """The bank of a check is the account of the partner at that bank"""
        partner = self.env["res.partner"].search([("name", "=", "OU20 check customer")])
        checks = self.env["l10n_latam.check"].search(
            [("payment_id.partner_id", "=", partner.id)], order="name"
        )
        self.assertEqual(len(checks), 2, "test data missing")
        self.assertEqual(checks[0].bank_account_id.account_number, "OU20CHK2")
        self.assertFalse(checks[1].bank_account_id)
