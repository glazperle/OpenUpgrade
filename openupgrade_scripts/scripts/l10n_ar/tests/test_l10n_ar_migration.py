from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nArMigration(TransactionCase):
    def _partner(self, name):
        partner = self.env["res.partner"].search([("name", "=", name)])
        self.assertTrue(partner, f"test data missing: {name}")
        return partner

    def test_identification_types(self):
        """
        Numbers of identification types other than the CUIT moved from vat to
        the additional identifiers, the ARCA code is the one of v19
        """
        expected = {
            "OU20 AR DNI": ("AR_DNI", "20123456", "96"),
            "OU20 AR DNI contact": ("AR_DNI", "20123456", "96"),
            "OU20 AR CI": ("AR_CI", "1234567", "3"),
            "OU20 AR passport": ("PASSPORT", "AB123456", "94"),
            "OU20 AR foreign id": ("OTHER", "X9876", "91"),
        }
        for name, (key, number, code) in expected.items():
            partner = self._partner(name)
            self.assertFalse(partner.vat, name)
            self.assertEqual(partner.additional_identifiers, {key: number}, name)
            self.assertEqual(partner.l10n_ar_afip_code, code, name)
            self.assertEqual(partner.l10n_ar_afip_id_value, number, name)

    def test_cuit(self):
        """The CUIT stays the tax id"""
        partner = self._partner("OU20 AR CUIT")
        self.assertEqual(partner.vat, "20222222223")
        self.assertFalse(partner.additional_identifiers)
        self.assertEqual(partner.l10n_ar_afip_code, "80")

    def test_final_consumer(self):
        """The anonymous final consumer gets its identifier of v20"""
        partner = self.env.ref("l10n_ar.par_cfa")
        self.assertEqual(partner.additional_identifiers, {"AR_SIGD": "0"})
        self.assertEqual(partner.l10n_ar_afip_code, "99")
