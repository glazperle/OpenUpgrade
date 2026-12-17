from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nNoMigration(TransactionCase):
    def test_bronnoysund_number(self):
        """The Bronnoysund number is the identifier NO_EN"""
        partner = self.env["res.partner"].search([("name", "=", "OU20 NO partner")])
        self.assertTrue(partner, "test data missing")
        self.assertEqual(partner.additional_identifiers, {"NO_EN": "974760673"})
        self.assertEqual(partner.l10n_no_bronnoysund_number, "974760673")
