from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nClMigration(TransactionCase):
    def _partner(self, name):
        partner = self.env["res.partner"].search([("name", "=", name)])
        self.assertTrue(partner, f"test data missing: {name}")
        return partner

    def test_identification_types(self):
        """Numbers of identification types other than the tax id moved from vat"""
        expected = {
            "OU20 CL RUN": ("CL_RUN", "11111111-1"),
            "OU20 CL foreign id card": ("OTHER", "X123456"),
        }
        for name, (key, number) in expected.items():
            partner = self._partner(name)
            self.assertFalse(partner.vat, name)
            self.assertEqual(partner.additional_identifiers, {key: number}, name)

    def test_tax_id(self):
        """The tax id stays in vat"""
        partner = self._partner("OU20 CL RUT")
        self.assertEqual(partner.vat, "76086428-5")
        self.assertFalse(partner.additional_identifiers)

    def test_bank_code(self):
        """The bank code of the bank is the clearing number of the account"""
        account = self.env["res.partner.bank"].search(
            [("account_number", "=", "OU20CL0001")]
        )
        self.assertTrue(account, "test data missing")
        self.assertEqual(
            account.clearing_label_id, self.env.ref("base.clearing_label_cl")
        )
        self.assertEqual(account.clearing_number, "012")
