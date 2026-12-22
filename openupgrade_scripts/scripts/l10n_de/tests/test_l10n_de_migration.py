from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nDeMigration(TransactionCase):
    def _identifiers(self, name):
        company = self.env["res.company"].search([("name", "=", name)])
        return company.partner_id.additional_identifiers

    def test_register_number_in_din5008_footer(self):
        """
        Test that the register number of German companies stays on their documents
        """
        self.assertEqual(
            self._identifiers("OU20 German company").get("DE_HRB"), "HRB 12345"
        )
        self.assertNotIn("DE_HRB", self._identifiers("OU20 other company"))
