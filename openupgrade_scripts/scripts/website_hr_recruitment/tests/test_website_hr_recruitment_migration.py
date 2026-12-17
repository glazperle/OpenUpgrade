from odoo import fields
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteHrRecruitmentMigration(TransactionCase):
    def test_published_date(self):
        """Test that the v19 date of publication is kept as datetime"""
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_hr_recruitment.ids"
        )
        self.assertTrue(stored, "test data missing")
        job = self.env["hr.job"].browse(int(stored))
        self.assertTrue(job.is_published)
        self.assertEqual(
            job.published_date, fields.Datetime.to_datetime("2025-05-05 00:00:00")
        )
