from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nCoMigration(TransactionCase):
    def _partner(self, name):
        partner = self.env["res.partner"].search([("name", "=", name)])
        self.assertTrue(partner, f"test data missing: {name}")
        return partner

    def test_identification_types(self):
        """Numbers of identification types other than the tax id moved from vat"""
        expected = {
            "OU20 CO citizen id": ("CO_CC", "1020304050"),
            "OU20 CO PPT": ("CO_PPT", "998877"),
        }
        for name, (key, number) in expected.items():
            partner = self._partner(name)
            self.assertFalse(partner.vat, name)
            self.assertEqual(partner.additional_identifiers, {key: number}, name)
        codes = {
            "OU20 CO citizen id": "13",
            "OU20 CO PPT": "48",
        }
        for name, code in codes.items():
            self.assertEqual(self._partner(name).l10n_co_dian_id_code, code, name)

    def test_tax_id(self):
        """The tax id stays in vat"""
        partner = self._partner("OU20 CO NIT")
        self.assertEqual(partner.vat, "900373115")
        self.assertFalse(partner.additional_identifiers)
