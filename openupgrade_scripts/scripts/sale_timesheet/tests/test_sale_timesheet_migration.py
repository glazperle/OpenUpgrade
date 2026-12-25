from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestSaleTimesheetMigration(TransactionCase):
    def test_analytic_line_access(self):
        """
        Test that the analytic line rules of account are inactive as in a new
        install, so invoicing users do not see the timesheets of projects
        """
        for xmlid in (
            "account.account_analytic_line_rule_billing_user",
            "account.account_analytic_line_rule_readonly_user",
        ):
            self.assertFalse(self.env.ref(xmlid).active, xmlid)
        for xmlid in (
            "sale_timesheet.account_analytic_line_rule_billing_user",
            "sale_timesheet.account_analytic_line_rule_readonly_user",
        ):
            self.assertTrue(self.env.ref(xmlid).active, xmlid)
        user = self.env["res.users"].search([("login", "=", "ou20_billing")])
        self.assertTrue(user, "test data of the billing user missing")
        Line = self.env["account.analytic.line"]
        self.assertTrue(Line.search_count([("project_id", "!=", False)]))
        self.assertFalse(
            Line.with_user(user).search_count([("project_id", "!=", False)])
        )
        self.assertTrue(Line.with_user(user).has_access("read"))

    def test_invoiced_timesheet(self):
        """Test that the invoice of a timesheet is kept as reinvoice_move_id"""
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_sale_timesheet.invoiced"
        )
        self.assertTrue(stored, "test data of the invoiced timesheet missing")
        line_id, invoice_id = (int(x) for x in stored.split(","))
        line = self.env["account.analytic.line"].browse(line_id)
        self.assertEqual(line.reinvoice_move_id.id, invoice_id)

    def test_invoice_template_timesheet_report(self):
        """Test that the invoice templates attach the timesheet report"""
        report = self.env.ref("sale_timesheet.timesheet_report_account_move")
        for xmlid in (
            "account.email_template_edi_invoice",
            "account.email_template_edi_self_billing_invoice",
        ):
            template = self.env.ref(xmlid)
            self.assertIn(report, template.report_template_ids, xmlid)


@openupgrade_test
class TestSaleTimesheetMigrationEnd(TransactionCase):
    """Lines without v19 type are computed in the end-migration of sale_project"""

    test_tags = {"openupgrade", "post_install"}

    def test_timesheet_billable_type(self):
        """
        Test that the v19 billable type of timesheets is mapped, and that
        timesheets without one are computed with the rules of sale_timesheet
        (costs, by order line), not with the generic ones of sale_project
        """
        timesheets = self.env["account.analytic.line"].search(
            [("name", "=like", "OU20 timesheet %")]
        )
        self.assertEqual(len(timesheets), 4, "test data of the timesheets missing")
        self.assertEqual(
            {t.name: (t.billable_type, t.category_report) for t in timesheets},
            {
                "OU20 timesheet non billable": ("09_non_billable", "costs"),
                "OU20 timesheet revenues": ("04_billable_time", "costs"),
                "OU20 timesheet not computed": ("09_non_billable", "costs"),
                "OU20 timesheet on order line": ("04_billable_time", "costs"),
            },
        )

    def test_filters(self):
        """Test that saved filters use the billable type and the reinvoice move"""
        for model in ("account.analytic.line", "timesheets.analysis.report"):
            saved = self.env["ir.filters"].search([("name", "=", f"OU20 {model}")])
            self.assertEqual(
                saved.domain,
                "['|', ('billable_type', 'in', ['04_billable_time', "
                "'09_non_billable', '10_service_revenues', "
                "'11_other_revenues', '30_other_costs']), "
                "('reinvoice_move_id', '=', False)]",
            )
            self.assertEqual(saved.context, "{'group_by': ['billable_type']}")
            self.env[model].search_count(saved._get_eval_domain())
