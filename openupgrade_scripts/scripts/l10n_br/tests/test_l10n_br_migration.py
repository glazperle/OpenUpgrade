from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nBrMigration(TransactionCase):
    def _partner(self, name):
        partner = self.env["res.partner"].search([("name", "=", name)])
        self.assertTrue(partner, f"test data missing: {name}")
        return partner

    def test_identification_types(self):
        """Numbers of identification types other than the tax id moved from vat"""
        expected = {
            "OU20 BR CPF": ("BR_CN", "52998224725"),
        }
        for name, (key, number) in expected.items():
            partner = self._partner(name)
            self.assertFalse(partner.vat, name)
            self.assertEqual(partner.additional_identifiers, {key: number}, name)

    def test_tax_id(self):
        """The tax id stays in vat"""
        partner = self._partner("OU20 BR CNPJ")
        self.assertEqual(partner.vat, "16727230000197")
        self.assertFalse(partner.additional_identifiers)
