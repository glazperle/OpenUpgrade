from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nIdEfakturCoretaxMigration(TransactionCase):
    def test_partner_identifiers(self):
        """The TKU is the identifier ID_TKU, the NIK the buyer document number"""
        partner = self.env["res.partner"].search([("name", "=", "OU20 ID partner")])
        self.assertTrue(partner, "test data missing")
        self.assertEqual(partner.additional_identifiers, {"ID_TKU": "000001"})
        self.assertEqual(partner._l10n_id_efaktur_tku_branch(), "000001")
        self.assertEqual(partner.l10n_id_buyer_document_number, "3171234567890123")
