from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestSaleProjectMigration(TransactionCase):
    """billable_type is computed in the end-migration: checked post install"""

    test_tags = {"openupgrade", "post_install"}

    def test_billable_type(self):
        """
        Test that the new billable type and report category of analytic lines
        without project are computed, and that every line has a category
        """
        lines = self.env["account.analytic.line"].search(
            [("name", "=like", "OU20 billable %")]
        )
        self.assertEqual(len(lines), 4, "test data of the billable type missing")
        self.assertEqual(
            {line.name: (line.billable_type, line.category_report) for line in lines},
            {
                "OU20 billable cost": ("30_other_costs", "costs"),
                "OU20 billable revenue": ("11_other_revenues", "revenues"),
                "OU20 billable material": ("19_materials", "revenues"),
                "OU20 billable vendor bill": ("12_vendor_bill", "costs"),
            },
        )
        self.env.cr.execute(
            "SELECT count(*) FROM account_analytic_line WHERE category_report IS NULL"
        )
        self.assertFalse(self.env.cr.fetchone()[0])
