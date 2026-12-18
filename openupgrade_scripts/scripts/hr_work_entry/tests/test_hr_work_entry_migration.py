from unittest import SkipTest

from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestHrWorkEntryMigration(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not cls.env["hr.work.entry.type"].search([("code", "=", "OU20WORK")]):
            raise SkipTest("hr_work_entry was installed during the migration")

    def _types(self, code):
        return (
            self.env["hr.work.entry.type"]
            .with_context(active_test=False)
            .search([("code", "=", code), ("country_id", "=", False)])
        )

    def test_generic_types(self):
        """
        Test that the generic types of v19 became the generic types of v20, with the
        v20 codes unless changed by hand, and that no duplicates were created
        """
        attendance = self.env.ref("hr_work_entry.generic_work_entry_type_attendance")
        self.assertEqual(attendance.code, "002.00")
        self.assertEqual(attendance.count_as, "working_time")
        self.assertEqual(attendance.with_context(lang="en_US").name, "Work")
        self.assertEqual(
            self.env.ref(
                "hr_work_entry.generic_hr_work_entry_type_out_of_contract"
            ).name,
            "OU20 out",
        )
        self.assertFalse(self._types("WORK100"))
        self.assertEqual(
            self.env.ref("hr_work_entry.generic_work_entry_type_sick_leave").code,
            "013.00",
        )
        self.assertEqual(
            self.env.ref("hr_work_entry.generic_work_entry_type_overtime").code,
            "OU20OT",
        )
        home_working = self.env.ref(
            "hr_work_entry.generic_work_entry_type_home_working"
        )
        self.assertEqual(home_working.count_as, "working_time")
        self.assertEqual(
            self.env.ref("hr_work_entry.generic_work_entry_type_unpaid_leave").count_as,
            "absence",
        )
        for code in ("LEAVE100", "LEAVE105", "002.00", "013.00", "016.00", "158.00"):
            self.assertEqual(len(self._types(code)), 1, code)

    def test_l10n_codes(self):
        """Test that the v20 codes of the localized types are set"""
        bank_holiday = self.env.ref(
            "hr_work_entry.l10n_be_work_entry_type_bank_holiday"
        )
        self.assertEqual(bank_holiday.code, "006.00")
        self.assertEqual(bank_holiday.count_as, "absence")

    def test_same_code_adopted(self):
        """
        Test that an existing type with the code and country of a new v20 type
        becomes that type
        """
        public_holiday = self.env.ref(
            "hr_work_entry.generic_work_entry_type_public_holiday"
        )
        self.assertEqual(public_holiday.name, "OU20 public holiday")
        self.assertEqual(len(self._types("006.00")), 1)

    def test_count_as(self):
        """Test that count_as follows the v19 is_leave"""
        self.assertEqual(self._types("OU20ABS").count_as, "absence")
        self.assertEqual(self._types("OU20WORK").count_as, "working_time")

    def test_generation_cron_removed(self):
        """Test that the cron generating work entries is gone"""
        self.assertFalse(
            self.env.ref(
                "hr_work_entry.ir_cron_generate_missing_work_entries",
                raise_if_not_found=False,
            )
        )

    def test_renamed_type_translation(self):
        """
        Test that the outdated translation of a type whose name v20 changes is gone
        (the module's translations are loaded after the migration script)
        """
        work_entry_type = self.env.ref(
            "hr_work_entry.l10n_be_work_entry_type_bank_holiday",
            raise_if_not_found=False,
        )
        if not work_entry_type:
            self.skipTest("the type is not in the database")
        self.env.flush_all()
        self.env.cr.execute(
            "SELECT name->>'fr_FR' FROM hr_work_entry_type WHERE id = %s",
            (work_entry_type.id,),
        )
        self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")

    def test_legacy_work_entries(self):
        """
        Test that the work entries of v19 are kept, but their foreign keys are gone
        so that they don't prevent deleting the employee
        """
        employee = self.env["hr.employee"].search(
            [("name", "=", "OU20 work entry employee")]
        )
        self.assertEqual(len(employee), 1)
        self.env.cr.execute(
            "SELECT count(*) FROM hr_work_entry WHERE employee_id = %s", (employee.id,)
        )
        self.assertEqual(self.env.cr.fetchone()[0], 1)
        self.env.cr.execute(
            """
            SELECT count(*) FROM pg_constraint
            WHERE conrelid = 'hr_work_entry'::regclass AND contype = 'f'
            """
        )
        self.assertEqual(self.env.cr.fetchone()[0], 0)
        employee.unlink()
        self.env.flush_all()
