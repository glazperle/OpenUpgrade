from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestOnboardingMigration(TransactionCase):
    def test_done_icon(self):
        """
        Test that the Font Awesome icons of the steps become Material Symbols icons
        """
        steps = self.env["onboarding.onboarding.step"].search([])
        if not steps:
            self.skipTest("no onboarding steps")
        self.assertFalse(
            steps.filtered(lambda s: (s.done_icon or "").startswith("fa-"))
        )
        step_id = (
            self.env["ir.config_parameter"]
            .sudo()
            .get_int("openupgrade_test_onboarding.step_id")
        )
        self.assertEqual(
            self.env["onboarding.onboarding.step"].browse(step_id).done_icon, "check"
        )
        self.assertIn("star", steps.mapped("done_icon"))
