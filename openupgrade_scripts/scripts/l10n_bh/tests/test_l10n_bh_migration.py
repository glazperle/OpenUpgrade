from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nBhMigration(TransactionCase):
    def test_states(self):
        """The partner is in the base state of the same name, the old one is gone"""
        partner = self.env["res.partner"].search([("name", "=", "OU20 BH partner")])
        self.assertTrue(partner, "test data missing")
        self.assertEqual(partner.state_id, self.env.ref("base.state_bh_15"))
        self.assertFalse(self.env.ref("l10n_bh.state_bh_3", raise_if_not_found=False))
        country = self.env.ref("base.bh")
        states = self.env["res.country.state"].search([("country_id", "=", country.id)])
        self.assertEqual(len(states), len(set(states.mapped("name"))))
