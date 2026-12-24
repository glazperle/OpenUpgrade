from datetime import date

from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestHrHolidaysMigration(TransactionCase):
    def _type(self, name):
        work_entry_type = (
            self.env["hr.work.entry.type"]
            .with_context(active_test=False, lang="en_US")
            .search([("name", "=", name)])
        )
        self.assertEqual(len(work_entry_type), 1, name)
        return work_entry_type

    def _country_of_global_types(self):
        """
        The country the leave types without country got: the one of all companies
        with a country, if the v20 data has time types of it
        """
        countries = self.env["res.company"].search([]).partner_id.country_id
        if len(countries) != 1:
            return None
        country_types = (
            self.env["hr.work.entry.type"]
            .with_context(active_test=False)
            .search([("country_id", "=", countries.id)])
        )
        data = self.env["ir.model.data"].search_count(
            [
                ("model", "=", "hr.work.entry.type"),
                ("module", "=", "hr_work_entry"),
                ("res_id", "in", country_types.ids),
            ]
        )
        return countries if data else None

    def _leave(self, notes):
        leave = self.env["hr.leave"].search([("notes", "=", notes)])
        self.assertEqual(len(leave), 1, notes)
        return leave

    def test_standard_type_merged(self):
        """
        Test that Paid Time Off became the legal leave type (016.00) of v20 with its
        time off settings: the generic type, or when all companies with a country
        have the same and the v20 data has types of it, the type of that country
        (a new one if the data has no 016.00 type). Its allocations and accrual
        plans follow
        """
        paid = self.env.ref("hr_holidays.leave_type_paid_time_off")
        self.assertEqual(paid._name, "hr.work.entry.type")
        self.assertTrue(paid.code.startswith("016.00"))
        country = self._country_of_global_types()
        if country:
            self.assertEqual(paid.country_id, country)
            legal_leave = self.env["hr.work.entry.type"].search(
                [("code", "=", "016.00"), ("country_id", "=", country.id)]
            )
            if legal_leave:
                self.assertEqual(paid, legal_leave)
        else:
            self.assertEqual(
                paid, self.env.ref("hr_work_entry.generic_work_entry_type_legal_leave")
            )
        self.assertEqual(paid.with_context(lang="en_US").name, "Paid Time Off")
        self.assertTrue(paid.requires_allocation)
        self.assertTrue(paid.time_off_selectable)
        self.assertEqual(paid.count_as, "absence")
        self.assertEqual(paid.unit_of_measure, "day")
        # the allocation is on Paid Time Off or its copy for the employee's company,
        # with a plan of the same type (v20 requires it)
        allocation = self.env["hr.leave.allocation"].search(
            [("name", "=", "OU20 accrual")]
        )
        self.assertEqual(
            allocation.work_entry_type_id.with_context(lang="en_US").name,
            "Paid Time Off",
        )
        self.assertIn(
            allocation.work_entry_type_id,
            allocation.employee_id.company_id.allowed_work_entry_type_ids,
        )
        self.assertEqual(
            allocation.accrual_plan_id.work_entry_type_id,
            allocation.work_entry_type_id,
        )

    def test_plan_without_type(self):
        """
        Test that a plan without type used by allocations of two types became one
        plan per type, as v20 requires the type of the plan and of the allocation to
        be equal
        """
        allocations = self.env["hr.leave.allocation"].search(
            [("name", "like", "OU20 any plan")]
        )
        self.assertEqual(len(allocations), 2)
        for allocation in allocations:
            self.assertEqual(
                allocation.accrual_plan_id.work_entry_type_id,
                allocation.work_entry_type_id,
            )
        self.assertEqual(len(allocations.accrual_plan_id), 2)

    def test_country_copies(self):
        """
        Test that the time off of an employee of a company whose country has time
        types of its own moved to a type of that country, with the same balance
        (10 days allocated, 1 taken)
        """
        employee = self.env["hr.employee"].search([("name", "=", "OU20 BE employee")])
        allocation = self.env["hr.leave.allocation"].search(
            [("name", "=", "OU20 BE allocation")]
        )
        leave = self._leave("OU20 BE day")
        work_entry_type = leave.work_entry_type_id
        self.assertEqual(allocation.work_entry_type_id, work_entry_type)
        self.assertEqual(work_entry_type.country_id, self.env.ref("base.be"))
        self.assertEqual(
            work_entry_type.with_context(lang="en_US").name, "Paid Time Off"
        )
        self.assertIn(work_entry_type, employee.company_id.allowed_work_entry_type_ids)
        self.assertTrue(work_entry_type.requires_allocation)
        balance = work_entry_type.with_context(
            employee_id=employee.id, leave_date_from="2027-06-01"
        )
        self.assertEqual(balance.max_leaves, 10)
        self.assertEqual(balance.virtual_remaining_leaves, 9)

    def test_custom_type(self):
        """
        Test that a leave type without work entry type became a new one with its
        settings, attachments and leaves
        """
        custom = self._type("OU20 custom")
        self.assertEqual(custom.leave_validation_type, "manager")
        self.assertEqual(custom.request_unit, "hour")
        self.assertEqual(custom.unit_of_measure, "hour")
        self.assertFalse(custom.requires_allocation)
        self.assertEqual(custom.color, 7)
        self.assertEqual(custom.sequence, 42)
        self.assertTrue(custom.time_off_selectable)
        attachment = self.env["ir.attachment"].search([("name", "=", "OU20 note")])
        self.assertEqual(attachment.res_model, "hr.work.entry.type")
        self.assertEqual(attachment.res_id, custom.id)
        self.assertEqual(self._leave("OU20 hours").work_entry_type_id, custom)

    def test_data_types(self):
        """
        Test that the time types of the data that were no leave types are set up as
        in a new install (the data writes that only run on install)
        """
        attendance = self.env.ref("hr_work_entry.generic_work_entry_type_attendance")
        self.assertFalse(attendance.time_off_selectable)
        self.assertFalse(attendance.requires_allocation)
        sick = self.env.ref("hr_work_entry.fr_work_entry_type_sick_leave")
        self.assertFalse(sick.requires_allocation)
        self.assertTrue(sick.support_document)

    def test_archived_type(self):
        """Test that an archived leave type can't be selected in time off"""
        archived = self._type("OU20 archived")
        self.assertFalse(archived.active)
        self.assertFalse(archived.time_off_selectable)

    def test_shared_work_entry_type(self):
        """
        Test that more leave types of the work entry type of Paid Time Off became
        types of their own: the one of the company's country the legal leave type of
        that country, the one for all countries a new type
        """
        work_entry_type = self.env["hr.work.entry.type"].with_context(
            active_test=False, lang="en_US"
        )
        shared = work_entry_type.search([("name", "=", "OU20 shared")])
        if not shared:
            self.skipTest("hr_work_entry_holidays wasn't installed in v19")
        paid = self.env.ref("hr_holidays.leave_type_paid_time_off")
        self.assertNotEqual(shared, paid)
        self.assertTrue(shared.code.startswith("016.00"))
        # the type itself, not its copies for the companies of a country (created
        # after it)
        shared_global = work_entry_type.search(
            [("name", "=", "OU20 shared global")], order="id", limit=1
        )
        self.assertNotEqual(shared_global, paid)
        self.assertTrue(shared_global.code.startswith("016.00_"))
        if not self._country_of_global_types():
            self.assertFalse(shared_global.country_id)

    def test_localized_types(self):
        """Test that localized leave types became the types of the v20 data"""
        death = self.env.ref("hr_holidays.l10n_eg_leave_type_death")
        self.assertEqual(
            death, self.env.ref("hr_work_entry.l10n_eg_work_entry_type_death")
        )
        self.assertEqual(death.code, "Death Leave")
        annual = self.env.ref("hr_holidays.l10n_hk_leave_type_annual_leave")
        self.assertEqual(
            annual, self.env.ref("hr_work_entry.l10n_hk_work_entry_type_annual_leave")
        )
        self.assertEqual(annual.country_id, self.env.ref("base.hk"))

    def test_request_duration(self):
        """Test that half days and hours became request durations"""
        self.assertEqual(self._leave("OU20 afternoon").request_duration, "pm")
        self.assertEqual(self._leave("OU20 whole day").request_duration, "full")
        self.assertEqual(self._leave("OU20 hours").request_duration, "specific")
        self.assertEqual(self._leave("OU20 days").request_duration, "full")

    def test_accrual(self):
        """Test that the accrual dates and amounts keep their meaning"""
        allocation = self.env["hr.leave.allocation"].search(
            [("name", "=", "OU20 accrual")]
        )
        self.assertEqual(allocation.last_accrual, date(2030, 3, 1))
        self.assertEqual(allocation.lastcall, date(2030, 3, 15))
        self.assertEqual(allocation.nextcall, date(2030, 4, 1))
        self.assertEqual(allocation.yearly_accrued_days, 2.5)
        self.assertEqual(allocation.previous_carryover_number_of_days, 1.5)
        # the plan of the allocation, a copy if the allocation moved to the type of
        # its company's country
        level = allocation.accrual_plan_id.level_ids
        self.assertEqual(level.max_carriedover_duration, 5)

    def test_res_groups_employee(self):
        """
        Test that the internal users can use time off: v20 gives its permissions to a
        group that only new users get. The portal users don't
        """
        group = self.env.ref("hr_holidays.group_hr_holidays_employee")
        internal = self.env["res.users"].search(
            [("login", "=", "ou20_hr_holidays_internal")]
        )
        portal = self.env["res.users"].search(
            [("login", "=", "ou20_hr_holidays_portal")]
        )
        self.assertEqual(len(internal), 1)
        self.assertIn(group, internal.group_ids)
        self.assertNotIn(group, portal.group_ids)
        self.assertFalse(
            self.env["res.users"].search(
                [("share", "=", False), ("group_ids", "not in", group.ids)]
            )
        )

    def test_resource_leaves(self):
        """
        Test that the leaves of the resource calendar have the time type of their
        time off request, which the leave types merged into
        """
        leave = self._leave("OU20 calendar")
        self.assertEqual(leave.state, "validate")
        resource_leaves = self.env["resource.calendar.leaves"].search(
            [("holiday_id", "=", leave.id)]
        )
        self.assertTrue(resource_leaves)
        self.assertTrue(leave.work_entry_type_id)
        self.assertEqual(resource_leaves.work_entry_type_id, leave.work_entry_type_id)
        for resource_leave in self.env["resource.calendar.leaves"].search(
            [("holiday_id", "!=", False)]
        ):
            self.assertEqual(
                resource_leave.work_entry_type_id,
                resource_leave.holiday_id.work_entry_type_id,
            )

    def test_filters(self):
        """
        Saved filters and exports of the time off type use the work entry type
        """
        work_entry_type = self._type("OU20 approved")
        filters = self.env["ir.filters"].search([("name", "like", "OU20 hr.leave")])
        self.assertEqual(len(filters), 5)
        for saved in filters:
            self.assertEqual(
                saved.domain, f"[('work_entry_type_id', 'in', {work_entry_type.ids})]"
            )
            self.assertEqual(saved.context, "{'group_by': ['work_entry_type_id']}")
            self.env[saved.model_id].search_count(saved._get_eval_domain())
        export = self.env["ir.exports"].search([("name", "=", "OU20 time off export")])
        self.assertEqual(export.export_fields.name, "work_entry_type_id")
