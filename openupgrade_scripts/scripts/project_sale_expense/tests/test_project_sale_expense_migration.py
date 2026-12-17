from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestProjectSaleExpenseMigration(TransactionCase):
    """After the end-migration of sale_project, which computes the billable type"""

    test_tags = {"openupgrade", "post_install"}

    def test_expense_category(self):
        """
        Test that analytic lines of expenses get the expense category and count as
        expense costs, other lines keep theirs
        """
        lines = self.env["account.analytic.line"].search(
            [("move_line_id.expense_id.name", "=", "OU20 expense")]
        )
        self.assertTrue(lines)
        for line in lines:
            self.assertEqual(line.category, "expense")
            self.assertEqual(line.billable_type, "13_expense")
            self.assertEqual(line.category_report, "costs")
        other = self.env["account.analytic.line"].search(
            [("name", "=", "OU20 other cost")]
        )
        self.assertEqual(other.category, "other")
        self.assertEqual(other.billable_type, "30_other_costs")

    def test_expense_revenue(self):
        """
        Test that a revenue line of an expense order line counts as expense revenue
        """
        line = self.env["account.analytic.line"].search(
            [("name", "=", "OU20 expense revenue")]
        )
        self.assertEqual(line.billable_type, "18_expense_revenues")
        self.assertEqual(line.category_report, "revenues")
