from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nMxMigration(TransactionCase):
    def _accounts(self):
        partner = self.env["res.partner"].search([("name", "=", "OU20 MX partner")])
        self.assertTrue(partner, "test data missing")
        return self.env["res.partner.bank"].search([("partner_id", "=", partner.id)])

    def test_abm_code(self):
        """The ABM code of the bank is the clearing number of the accounts"""
        for account in self._accounts():
            self.assertEqual(
                account.clearing_label_id, self.env.ref("base.clearing_label_mx")
            )
            self.assertEqual(account.clearing_number, "072")

    def test_clabe(self):
        """
        A valid CLABE becomes the account number, the former number is in the
        notes; an invalid one (also one failing the checksum) stays in the notes
        """
        accounts = self._accounts()
        moved = accounts.filtered(lambda a: a.account_number == "072580010990000001")
        self.assertTrue(moved)
        self.assertEqual(moved.account_type, "clabe")
        self.assertIn("OU20MX0001", moved.note)
        kept = accounts.filtered(lambda a: a.account_number == "OU20MX0002")
        self.assertIn("CLABE: 1234", kept.note)
        # 18 digits that fail the checksum are no CLABE either
        kept = accounts.filtered(lambda a: a.account_number == "OU20MX0003")
        self.assertIn("CLABE: 072580010990000002", kept.note)
