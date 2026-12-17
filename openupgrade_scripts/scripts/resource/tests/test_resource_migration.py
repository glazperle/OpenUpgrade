from datetime import datetime
from zoneinfo import ZoneInfo

from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestResourceMigration(TransactionCase):
    def _calendar(self, name):
        calendar = self.env["resource.calendar"].search([("name", "=", name)])
        self.assertEqual(len(calendar), 1)
        return calendar

    def test_company_tz(self):
        """
        Test that the company keeps its partner's timezone rather than the one of
        its default calendar
        """
        company = self.env["res.company"].search(
            [("name", "=", "OU20 resource company")]
        )
        self.assertEqual(company.tz, "Asia/Tokyo")

    def test_two_weeks_calendar(self):
        """
        Test that a two weeks calendar becomes a variable calendar whose weeks
        alternate like in v19, a line without week type being in the first week
        """
        calendar = self._calendar("OU20 two weeks")
        self.assertEqual(calendar.calendar_type, "variable")
        self.assertTrue(all(calendar.attendance_ids.mapped("recurrency")))
        utc = ZoneInfo("UTC")
        # 2026-12-07 starts a first week (week_type '0' in v19)
        first_week = calendar.get_work_hours_count(
            datetime(2026, 12, 7, tzinfo=utc),
            datetime(2026, 12, 13, 23, 59, 59, tzinfo=utc),
            compute_leaves=False,
        )
        second_week = calendar.get_work_hours_count(
            datetime(2026, 12, 14, tzinfo=utc),
            datetime(2026, 12, 20, 23, 59, 59, tzinfo=utc),
            compute_leaves=False,
        )
        self.assertAlmostEqual(first_week, 12)
        self.assertAlmostEqual(second_week, 8)
        self.assertAlmostEqual(calendar.hours_per_week, 10)
        self.assertAlmostEqual(calendar.days_per_week, 1.5)

    def test_flexible_calendar(self):
        """
        Test that a flexible calendar has no lines and keeps its hours targets,
        with the days per week they imply
        """
        calendar = self._calendar("OU20 flexible")
        self.assertEqual(calendar.calendar_type, "undefined")
        self.assertFalse(calendar.attendance_ids)
        self.assertAlmostEqual(calendar.hours_per_week, 20)
        self.assertAlmostEqual(calendar.hours_per_day, 4)
        self.assertAlmostEqual(calendar.days_per_week, 5)

    def test_duration_based_calendar(self):
        """
        Test that the lines of a calendar based on duration are duration based and
        keep their duration
        """
        calendar = self._calendar("OU20 duration")
        self.assertEqual(calendar.calendar_type, "fixed")
        self.assertTrue(calendar._is_duration_based())
        self.assertEqual(calendar.attendance_ids.mapped("duration_hours"), [8])

    def test_attendance_cleanup(self):
        """
        Test that break, section and empty lines are removed, and that a line with
        hours but without duration gets it
        """
        calendar = self._calendar("OU20 breaks")
        self.assertEqual(
            sorted(calendar.attendance_ids.mapped("duration_hours")), [2, 4, 4]
        )

    def test_leaves_count_as(self):
        """
        Test that leaves of type 'other' count as working time, the others as
        absence
        """
        leaves = self.env["resource.calendar.leaves"].search(
            [("name", "in", ["OU20 leave leave", "OU20 other leave"])]
        )
        self.assertEqual(
            {leave.name: leave.count_as for leave in leaves},
            {"OU20 leave leave": "absence", "OU20 other leave": "working_time"},
        )

    def test_resource_without_calendar(self):
        """
        Test that a resource without calendar gets a fully flexible calendar of its
        company, whose full time is the one of the company, and that a timezone
        v20 doesn't offer anymore is mapped
        """
        resource = self.env["resource.resource"].search(
            [("name", "=", "OU20 flexible resource")]
        )
        calendar = resource.calendar_id
        self.assertTrue(calendar._is_fully_flexible())
        self.assertEqual(calendar.company_id, resource.company_id)
        self.assertAlmostEqual(
            calendar.full_time_required_hours,
            resource.company_id.resource_calendar_id.hours_per_week,
        )
        self.assertEqual(resource.tz, "Europe/Kyiv")
