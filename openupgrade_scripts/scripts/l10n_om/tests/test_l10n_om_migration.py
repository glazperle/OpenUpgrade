from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nOmMigration(TransactionCase):
    def test_states(self):
        """The partner is in the base state of the same name, the old one is gone"""
        partner = self.env["res.partner"].search([("name", "=", "OU20 OM partner")])
        self.assertTrue(partner, "test data missing")
        self.assertEqual(partner.state_id, self.env.ref("base.state_om_bu"))
        self.assertFalse(self.env.ref("l10n_om.state_om_02", raise_if_not_found=False))
        country = self.env.ref("base.om")
        states = self.env["res.country.state"].search([("country_id", "=", country.id)])
        self.assertEqual(len(states), len(set(states.mapped("name"))))
