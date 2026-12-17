from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nLbAccountMigration(TransactionCase):
    def test_states(self):
        """The partner is in the base state of the same name, the old one is gone"""
        partner = self.env["res.partner"].search([("name", "=", "OU20 LB partner")])
        self.assertTrue(partner, "test data missing")
        self.assertEqual(partner.state_id, self.env.ref("base.state_lb_ak"))
        self.assertFalse(
            self.env.ref("l10n_lb_account.state_lb_02_ar", raise_if_not_found=False)
        )
        country = self.env.ref("base.lb")
        states = self.env["res.country.state"].search([("country_id", "=", country.id)])
        self.assertEqual(len(states), len(set(states.mapped("name"))))
