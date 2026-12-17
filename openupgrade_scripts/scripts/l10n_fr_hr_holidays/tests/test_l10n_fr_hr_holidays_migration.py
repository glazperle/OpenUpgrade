from openupgradelib import openupgrade

from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nFrHrHolidaysMigration(TransactionCase):
    def test_reference_type(self):
        """
        The reference time off type becomes the work entry type it was merged into,
        or its copy for the country of the company
        """
        company = self.env["res.company"].search([("name", "=", "OU20 FR company")])
        cr = self.env.cr
        cr.execute(
            "SELECT l10n_fr_reference_leave_type FROM res_company WHERE id = %s",
            (company.id,),
        )
        leave_type_id = cr.fetchone()[0]
        self.assertTrue(leave_type_id, "test data missing")
        column = openupgrade.get_legacy_name("leave_type_id")
        copy_column = openupgrade.get_legacy_name("leave_type_copy_id")
        expected = None
        if openupgrade.column_exists(cr, "hr_work_entry_type", copy_column):
            # the copy of the country of the company comes first
            cr.execute(
                f"SELECT id FROM hr_work_entry_type WHERE {copy_column} = %s "
                "AND country_id = %s ORDER BY id LIMIT 1",
                (leave_type_id, company.country_id.id),
            )
            row = cr.fetchone()
            expected = row and row[0]
        if expected:
            pass
        elif openupgrade.column_exists(cr, "hr_work_entry_type", column):
            cr.execute(
                f"SELECT id FROM hr_work_entry_type WHERE {column} = %s "
                "ORDER BY id LIMIT 1",
                (leave_type_id,),
            )
            expected = cr.fetchone()[0]
        else:
            expected = (
                self.env["hr.work.entry.type"].search([("code", "=", "OU20FR")]).id
            )
        self.assertEqual(company.l10n_fr_reference_work_entry_type.id, expected)
