from odoo.tests import TransactionCase, tagged

from odoo.addons.openupgrade_framework import openupgrade_test


# the time rules get their allocation type in the end-migration
@tagged("-at_install", "post_install")
@openupgrade_test
class TestHrHolidaysAttendanceTimeRules(TransactionCase):
    def test_compensable_rule(self):
        """
        Test that a v19 rule giving extra hours back as time off becomes a time rule
        crediting a type that deducted extra hours, at 100 %
        """
        rule = self.env["hr.time.rule"].search(
            [("name", "=", "OU20 compensable evening")]
        )
        self.assertEqual(len(rule), 1)
        self.assertTrue(rule.allocation_type_id.requires_allocation)
        self.assertEqual(rule.leave_compensation_rate, 1.0)

    def test_credit_logged(self):
        """
        Test that the overtime attendance made from the compensable v19 line is
        logged on the allocation holding its hours, so that running the rules again
        does not credit it twice
        """
        employee = self.env["hr.employee"].search(
            [("name", "=", "OU20 compensable employee")]
        )
        output = self.env["hr.attendance"].search(
            [("employee_id", "=", employee.id), ("time_rule_id", "!=", False)]
        )
        self.assertEqual(len(output), 1)
        self.assertAlmostEqual(output.worked_hours, 2.0, places=4)
        self.assertAlmostEqual(employee.total_overtime, 2.0, places=4)
        log = self.env["hr.time.rule.allocation.log"].search(
            [("res_model", "=", "hr.attendance"), ("res_id", "=", output.id)]
        )
        self.assertEqual(len(log), 1)
        self.assertEqual(log.allocation_id.employee_id, employee)
        self.assertEqual(
            log.allocation_id.work_entry_type_id, output.time_rule_id.allocation_type_id
        )
        hours_per_day = employee._get_hours_per_day_batch(output.check_in.date()).get(
            employee.id
        )
        self.assertAlmostEqual(log.days, 2.0 / (hours_per_day or 8.0), places=4)
        # running the rules again takes the logged share back before crediting it
        allocation, log_days = log.allocation_id, log.days
        days = allocation.number_of_days
        self.env["hr.time.rule"]._reverse_allocation_credits(
            "hr.attendance", output.ids
        )
        self.assertAlmostEqual(allocation.number_of_days, days - log_days, places=4)
