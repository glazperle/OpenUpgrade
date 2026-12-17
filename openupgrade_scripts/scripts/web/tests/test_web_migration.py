from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebMigration(TransactionCase):
    def _company(self, name):
        company = self.env["res.company"].search([("name", "=", name)])
        self.assertTrue(company, "test data missing")
        return company

    def test_removed_layout(self):
        """
        Test that a company with a removed report layout gets the standard layout
        and keeps the table style of its v19 layout
        """
        company = self._company("OU20 boxed layout company")
        self.assertEqual(
            company.external_report_layout_id,
            self.env.ref("web.external_layout_standard"),
        )
        self.assertEqual(company.report_tables_id, "boxed")

    def test_kept_layout(self):
        """
        Test that a company keeps a layout that v20 still has and gets the table
        style of its v19 layout
        """
        company = self._company("OU20 wave layout company")
        self.assertEqual(
            company.external_report_layout_id,
            self.env.ref("web.external_layout_wave"),
        )
        self.assertEqual(company.report_tables_id, "striped")
