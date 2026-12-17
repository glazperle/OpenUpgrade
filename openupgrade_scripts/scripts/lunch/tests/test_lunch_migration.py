from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestLunchMigration(TransactionCase):
    def test_times_24h(self):
        """AM/PM times are hours of the day"""
        suppliers = self.env["lunch.supplier"].search([("name", "like", "OU20 %")])
        times = {s.name: s.automatic_email_time for s in suppliers}
        self.assertEqual(
            times,
            {"OU20 morning": 10.5, "OU20 afternoon": 15.25, "OU20 midnight": 24.0},
        )
        alert = self.env["lunch.alert"].search([("name", "=", "OU20 alert")])
        self.assertEqual(alert.notification_time, 13.5)
