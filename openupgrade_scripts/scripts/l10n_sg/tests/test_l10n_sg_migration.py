from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nSgMigration(TransactionCase):
    def test_unique_entity_number(self):
        """The UEN is the identifier SG_UEN"""
        partner = self.env["res.partner"].search([("name", "=", "OU20 SG partner")])
        self.assertTrue(partner, "test data missing")
        self.assertEqual(partner.additional_identifiers, {"SG_UEN": "00192200M"})
        self.assertEqual(partner.l10n_sg_unique_entity_number, "00192200M")
