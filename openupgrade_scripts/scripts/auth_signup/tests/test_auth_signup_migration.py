from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestAuthSignupMigration(TransactionCase):
    def test_noupdate_changes(self):
        """
        Test that the noupdate changes of the templates are loaded and the
        outdated translation of the changed body is gone (the module's v20
        translations are loaded after the migration script)
        """
        template = self.env.ref("auth_signup.set_password_email")
        self.assertEqual(template.email_layout_xmlid, "mail.mail_notification_layout")
        self.assertIn("This link is valid for", str(template.body_html))
        self.env.flush_all()
        self.env.cr.execute(
            "SELECT body_html->>'fr_FR' FROM mail_template WHERE id=%s",
            (template.id,),
        )
        self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")
