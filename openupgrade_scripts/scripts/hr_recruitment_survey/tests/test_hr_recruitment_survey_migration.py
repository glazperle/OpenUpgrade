from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestHrRecruitmentSurveyMigration(TransactionCase):
    def test_noupdate_changes(self):
        """Test that the interview invitation uses the v20 notification layout"""
        template = self.env.ref(
            "hr_recruitment_survey.mail_template_applicant_interview_invite"
        )
        self.assertEqual(template.email_layout_xmlid, "mail.mail_notification_layout")
