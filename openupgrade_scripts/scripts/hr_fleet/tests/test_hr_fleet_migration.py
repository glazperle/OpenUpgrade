from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestHrFleetMigration(TransactionCase):
    def test_fleet_manager_responsible(self):
        """
        Test that plan steps for the fleet manager ask for the responsible at launch
        """
        template = self.env["mail.activity.plan.template"].search(
            [("summary", "=", "OU20 return the car")]
        )
        self.assertEqual(template.responsible_type, "on_demand")

    def test_offboarding_fleet_deleted(self):
        """
        Test that the offboarding step of the fleet manager is deleted
        """
        self.assertFalse(
            self.env.ref("hr_fleet.offboarding_fleet", raise_if_not_found=False)
        )
