from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nUyMigration(TransactionCase):
    def _partner(self, name):
        partner = self.env["res.partner"].search([("name", "=", name)])
        self.assertTrue(partner, f"test data missing: {name}")
        return partner

    def test_identification_types(self):
        """Numbers of identification types other than the tax id moved from vat"""
        expected = {
            "OU20 UY CI": ("UY_CI", "12345672"),
            "OU20 UY other": ("UY_OTR", "A-1"),
        }
        for name, (key, number) in expected.items():
            partner = self._partner(name)
            self.assertFalse(partner.vat, name)
            self.assertEqual(partner.additional_identifiers, {key: number}, name)

    def test_tax_id(self):
        """The tax id stays in vat"""
        partner = self._partner("OU20 UY RUT")
        self.assertEqual(partner.vat, "215521750017")
        self.assertFalse(partner.additional_identifiers)

    def test_tax_office_kept(self):
        """The tax office partner of v19 stays"""
        self.assertTrue(self.env.ref("l10n_uy.partner_dgi", raise_if_not_found=False))
