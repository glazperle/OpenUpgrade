from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nFrAccountMigration(TransactionCase):
    def test_chart_template(self):
        """Companies with the v19 chart 'fr' use the chart of companies"""
        company = self.env["res.company"].search([("name", "=", "OU20 FR company")])
        self.assertTrue(company, "test data missing")
        self.assertEqual(company.chart_template, "fr_comp")
        self.assertIn(
            company.chart_template,
            self.env["account.chart.template"]._get_chart_template_mapping(),
        )
