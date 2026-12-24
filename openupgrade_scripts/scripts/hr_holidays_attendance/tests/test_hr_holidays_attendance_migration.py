from odoo.tests import TransactionCase, tagged

from odoo.addons.openupgrade_framework import openupgrade_test


# the allocations are made in the end-migration
@tagged("-at_install", "post_install")
@openupgrade_test
class TestHrHolidaysAttendanceMigration(TransactionCase):
    def _allocation(self, work_entry_type):
        allocation = self.env["hr.leave.allocation"].search(
            [
                ("employee_id.name", "=", "OU20 overtime employee"),
                ("work_entry_type_id", "=", work_entry_type.id),
            ]
        )
        self.assertEqual(len(allocation), 1)
        self.assertEqual(allocation.state, "validate")
        return allocation

    def test_extra_hours_allocations(self):
        """
        Test that the types that deducted extra hours require an allocation, that
        each gets an allocation for the time off taken on it, and that the main type
        (the one used most) also gets the extra hours left: 15 approved compensable
        hours, 2 hours and 1 day (7.6 hours on the employee's schedule) taken, 5.4
        hours left. The types are those of the time off: the types without country
        or their copies for the country of the employee's company
        """
        extra_hours_leave = self.env["hr.leave"].search(
            [("notes", "=", "OU20 extra hours")]
        )
        day_taken = self.env["hr.leave"].search(
            [("notes", "=", "OU20 compensation day")]
        )
        extra_hours = extra_hours_leave.work_entry_type_id
        compensation = day_taken.work_entry_type_id
        self.assertEqual(extra_hours.with_context(lang="en_US").name, "Extra Hours")
        self.assertEqual(
            compensation.with_context(lang="en_US").name, "OU20 compensation"
        )
        self.assertTrue(extra_hours.requires_allocation)
        self.assertTrue(compensation.requires_allocation)
        self.assertTrue(
            self.env.ref("hr_holidays.holiday_status_extra_hours").requires_allocation
        )
        self.assertAlmostEqual(self._allocation(extra_hours).number_of_hours, 2.0)
        # the day taken plus the 5.4 hours left
        self.assertAlmostEqual(self._allocation(compensation).number_of_hours, 13.0)

    def test_export(self):
        """Test that exports of the report use the new name of the time types"""
        export = self.env["ir.exports"].search(
            [("name", "=", "OU20 attendance report export")]
        )
        self.assertEqual(export.export_fields.name, "work_entry_type_names")
