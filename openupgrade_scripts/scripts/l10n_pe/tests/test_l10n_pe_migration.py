from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nPeMigration(TransactionCase):
    def _partner(self, name):
        partner = self.env["res.partner"].search([("name", "=", name)])
        self.assertTrue(partner, f"test data missing: {name}")
        return partner

    def test_identification_types(self):
        """Numbers of identification types other than the tax id moved from vat"""
        expected = {
            "OU20 PE DNI": ("PE_DNI", "40000004"),
            "OU20 PE passport": ("PASSPORT", "P7654321"),
        }
        for name, (key, number) in expected.items():
            partner = self._partner(name)
            self.assertFalse(partner.vat, name)
            self.assertEqual(partner.additional_identifiers, {key: number}, name)
        codes = {
            "OU20 PE DNI": "1",
            "OU20 PE passport": "7",
        }
        for name, code in codes.items():
            self.assertEqual(self._partner(name).l10n_pe_sunat_id_code, code, name)

    def test_tax_id(self):
        """The tax id stays in vat"""
        partner = self._partner("OU20 PE RUC")
        self.assertEqual(partner.vat, "20557912879")
        self.assertFalse(partner.additional_identifiers)

    def test_bank_code(self):
        """The bank code of the bank is the clearing number of the account"""
        account = self.env["res.partner.bank"].search(
            [("account_number", "=", "OU20PE0001")]
        )
        self.assertTrue(account, "test data missing")
        self.assertEqual(
            account.clearing_label_id, self.env.ref("base.clearing_label_pe")
        )
        self.assertEqual(account.clearing_number, "002")
