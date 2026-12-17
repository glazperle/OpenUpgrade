from odoo import fields
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestHrAttendanceMigration(TransactionCase):
    def _employee(self, name):
        return self.env["hr.employee"].search([("name", "=", name)])

    def _attendances(self, name):
        """The attendances of the employee that are no overtime"""
        return self.env["hr.attendance"].search(
            [("employee_id.name", "=", name), ("time_rule_id", "=", False)],
            order="check_in",
        )

    def _parameter(self, key):
        self.env.cr.execute(
            "SELECT value FROM ir_config_parameter WHERE key = %s", (key,)
        )
        return float(self.env.cr.fetchone()[0])

    def test_attendance_validation(self):
        """
        Test that extra hours approved by a manager in v19 become the manual
        validation of worked days
        """
        be_company = self.env["res.company"].search(
            [("name", "=", "OU20 attendance company")]
        )
        self.assertEqual(be_company.attendance_validation, "manual_validation")
        self.assertEqual(
            self.env.ref("base.main_company").attendance_validation, "no_validation"
        )

    def test_state(self):
        """
        Test that attendances with extra hours to approve are draft, decided or
        refused extra hours keep the worked time validated and open attendances
        follow the validation of their company
        """
        mixed, to_approve, refused, open_be = self._attendances("OU20 attendance be")
        self.assertEqual(mixed.state, "validated")
        self.assertEqual(to_approve.state, "draft")
        self.assertEqual(refused.state, "validated")
        self.assertFalse(open_be.check_out)
        self.assertEqual(open_be.state, "draft")
        approved, open_us = self._attendances("OU20 attendance us").filtered(
            lambda a: a.check_in.weekday() != 5
        )
        self.assertEqual(approved.state, "validated")
        self.assertFalse(open_us.check_out)
        self.assertEqual(open_us.state, "validated")

    def test_work_entry_type(self):
        """
        Test that attendances get the attendance type of the company of their
        employee
        """
        be_attendances = self._attendances("OU20 attendance be")
        be_type = be_attendances.employee_id.company_id.attendance_work_entry_type_id
        self.assertEqual(be_type.country_id, self.env.ref("base.be"))
        self.assertEqual(be_attendances.work_entry_type_id, be_type)
        us_attendances = self._attendances("OU20 attendance us")
        self.assertEqual(
            us_attendances.work_entry_type_id,
            self.env.ref("base.main_company").attendance_work_entry_type_id,
        )
        self.assertFalse(
            self.env["hr.attendance"].search_count([("work_entry_type_id", "=", False)])
        )

    def test_day_and_hours(self):
        """
        Test that the weekday is filled, the worked hours keep their v19 value and
        the schedule break v19 took out stays out when they are computed again
        """
        to_approve = self._attendances("OU20 attendance be")[1]
        self.assertEqual(to_approve.day_of_date, "0")
        v19_hours = self._parameter("ou20.hr_attendance.worked_hours")
        self.assertLess(v19_hours, 11.0)
        self.assertAlmostEqual(to_approve.worked_hours, v19_hours)
        self.assertAlmostEqual(to_approve.break_duration, 11.0 - v19_hours, places=4)
        to_approve._compute_worked_hours()
        self.assertAlmostEqual(to_approve.worked_hours, v19_hours, places=4)

    def test_converted_rules(self):
        """
        Test that the rules made by hand become time rules for the employees of
        their ruleset, and that these employees leave the default rule
        """
        employee = self._employee("OU20 attendance custom")
        attendance_type = employee.company_id.attendance_work_entry_type_id
        rules = self.env["hr.time.rule"].search([("name", "like", "OU20 %")])
        weekly = rules.filtered(lambda rule: rule.name == "OU20 weekly")
        self.assertEqual(weekly.working_hours_mode, "week")
        self.assertEqual(weekly.expected_hours, 30.0)
        self.assertEqual(weekly.amount_rate, 1.25)
        self.assertEqual(weekly.condition_work_entry_type_ids, attendance_type)
        night = rules.filtered(lambda rule: rule.name == "OU20 night")
        self.assertEqual(night.working_hours_mode, "day")
        self.assertFalse(night.expected_hours)
        self.assertEqual((night.timing_start, night.timing_stop), (20.0, 24.0))
        self.assertTrue(night.apply_monday and night.apply_friday)
        self.assertFalse(night.apply_saturday or night.apply_sunday)
        self.assertFalse(night.apply_on_public_holidays)
        self.assertEqual(night.amount_rate, 2.0)
        for rule in weekly | night:
            self.assertEqual(rule._get_applicable_employees(employee), employee)
            self.assertEqual(rule.threshold_operator, "exceed")
        self.assertFalse(rules.filtered(lambda r: r.name == "OU20 outside schedule"))
        default_rule = self.env.ref("hr_work_entry.hr_time_rule_employee_schedule")
        self.assertFalse(default_rule._get_applicable_employees(employee))
        self.assertTrue(
            default_rule._get_applicable_employees(self._employee("OU20 attendance us"))
        )

    def test_default_rule(self):
        """
        Test that the default time rule keeps to the employees of the v19 default
        ruleset and to new employees, and counts the attendance types of their
        companies
        """
        default_rule = self.env.ref("hr_work_entry.hr_time_rule_employee_schedule")
        self.assertFalse(
            default_rule._get_applicable_employees(
                self._employee("OU20 attendance none")
            )
        )
        new_employee = self.env["hr.employee"].create(
            {"name": "OU20 attendance new", "company_id": self.env.company.id}
        )
        self.assertEqual(
            default_rule._get_applicable_employees(new_employee), new_employee
        )
        self.assertAlmostEqual(default_rule.employer_tolerance, 0.1)
        ae_employee = self._employee("OU20 attendance ae")
        self.assertEqual(
            default_rule._get_applicable_employees(ae_employee), ae_employee
        )
        ae_rule = self.env.ref("hr_work_entry.hr_time_rule_l10n_ae_day_time")
        self.assertFalse(ae_rule._get_applicable_employees(ae_employee))
        for name in ("OU20 attendance be", "OU20 attendance us"):
            employee = self._employee(name)
            self.assertEqual(default_rule._get_applicable_employees(employee), employee)
            self.assertIn(
                employee.company_id.attendance_work_entry_type_id,
                default_rule.condition_work_entry_type_ids,
            )

    def test_overtime_attendances(self):
        """
        Test that the decided v19 extra hours become overtime attendances cut from
        the end of their attendance, that the worked time stays the same and that
        total_overtime keeps its v19 value
        """
        employee = self._employee("OU20 attendance custom")
        source = self._attendances("OU20 attendance custom")
        outputs = source.overtime_attendance_ids
        self.assertTrue(outputs)
        self.assertEqual(set(outputs.mapped("state")), {"validated"})
        self.assertEqual(
            source.check_in, fields.Datetime.to_datetime("2026-11-02 07:00:00")
        )
        self.assertEqual(
            max(outputs.mapped("check_out")),
            fields.Datetime.to_datetime("2026-11-02 22:00:00"),
        )
        self.assertEqual(source.check_out, min(outputs.mapped("check_in")))
        self.assertAlmostEqual(
            source.worked_hours + sum(outputs.mapped("worked_hours")), 14.0, places=4
        )
        # the night line keeps its rule, the line of the rule not converted gets the
        # employee's rule of closest rate (1.0: weekly 1.25, not night 2.0)
        night = outputs.filtered(lambda a: a.time_rule_id.name == "OU20 night")
        self.assertAlmostEqual(night.worked_hours, 2.0, places=4)
        self.assertEqual(
            night.work_entry_type_id, night.time_rule_id.work_entry_type_id
        )
        self.assertEqual((outputs - night).time_rule_id.mapped("name"), ["OU20 weekly"])
        for output in outputs:
            self.assertEqual(
                output.time_rule_id._get_applicable_employees(employee), employee
            )
        for name in ("OU20 attendance custom", "OU20 attendance us"):
            employee = self._employee(name)
            self.assertAlmostEqual(
                employee.total_overtime,
                self._parameter(f"ou20.hr_attendance.total_overtime.{employee.id}"),
                places=4,
            )

    def test_overtime_attendance_in_place(self):
        """
        Test that an attendance that is all extra hours becomes the overtime
        attendance itself, as v20 does
        """
        saturday = self.env["hr.attendance"].search(
            [
                ("employee_id.name", "=", "OU20 attendance us"),
                ("check_in", "=", "2026-10-31 09:00:00"),
            ]
        )
        self.assertEqual(len(saturday), 1)
        self.assertTrue(saturday.time_rule_id)
        self.assertFalse(saturday.source_attendance_id)
        self.assertFalse(saturday.overtime_attendance_ids)
        self.assertEqual(saturday.state, "validated")
        self.assertAlmostEqual(saturday.worked_hours, 3.0, places=4)
        self.assertEqual(
            saturday.work_entry_type_id, saturday.time_rule_id.work_entry_type_id
        )

    def test_overtime_attendances_decided_by_manager(self):
        """
        Test that refused extra hours become refused overtime attendances and that
        extra hours still to approve are left to the validation in v20
        """
        mixed, to_approve, refused, _open = self._attendances("OU20 attendance be")
        self.assertEqual(refused.overtime_attendance_ids.mapped("state"), ["refused"])
        self.assertEqual(
            sorted(mixed.overtime_attendance_ids.mapped("state")),
            ["refused", "validated"],
        )
        self.assertAlmostEqual(
            mixed.overtime_attendance_ids.filtered(
                lambda a: a.state == "refused"
            ).worked_hours,
            0.5,
            places=4,
        )
        self.assertFalse(to_approve.overtime_attendance_ids)

    def test_obsolete_rulesets(self):
        """
        Test that the xmlids of the obsolete overtime records are gone and the
        records stay in their table
        """
        self.assertFalse(
            self.env["ir.model.data"].search_count(
                [
                    ("module", "=", "hr_attendance"),
                    ("model", "like", "hr.attendance.overtime."),
                ]
            )
        )
        self.env.cr.execute(
            "SELECT 1 FROM hr_attendance_overtime_ruleset WHERE name = 'OU20 ruleset'"
        )
        self.assertTrue(self.env.cr.fetchone())
