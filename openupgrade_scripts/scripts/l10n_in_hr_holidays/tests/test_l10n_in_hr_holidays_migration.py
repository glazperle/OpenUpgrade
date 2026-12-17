from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestL10nInHrHolidaysMigration(TransactionCase):
    def test_sandwich_leave(self):
        """
        The settings of the time off type are on the work entry type it became, and
        on its copies for the companies of other countries
        """
        work_entry_types = (
            self.env["hr.work.entry.type"]
            .with_context(active_test=False)
            .search([("name", "=", "OU20 IN sandwich")])
        )
        self.assertTrue(work_entry_types, "test data missing")
        for work_entry_type in work_entry_types:
            self.assertTrue(work_entry_type.l10n_in_is_sandwich_leave)
            self.assertTrue(work_entry_type.l10n_in_is_limited_to_optional_days)
