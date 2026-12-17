from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteSlidesSurveyMigration(TransactionCase):
    def test_noupdate_changes(self):
        """Test that the noupdate changes of the mail templates are loaded"""
        self.assertEqual(
            self.env.ref(
                "website_slides_survey.mail_template_user_input_certification_failed"
            ).email_layout_xmlid,
            "mail.mail_notification_light",
        )
