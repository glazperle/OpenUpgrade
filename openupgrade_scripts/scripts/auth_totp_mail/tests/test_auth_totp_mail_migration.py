from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestAuthTotpMailMigration(TransactionCase):
    def test_noupdate_changes(self):
        """
        Test that the templates get the v20 layout and body, a field v20 does not
        update keeps its value, and the outdated translation of the changed body
        is gone (the module's v20 translations are loaded after the migration
        script)
        """
        invite = self.env.ref("auth_totp_mail.mail_template_totp_invite")
        code = self.env.ref("auth_totp_mail.mail_template_totp_mail_code")
        self.assertEqual(invite.email_layout_xmlid, "mail.mail_notification_light")
        self.assertEqual(code.email_layout_xmlid, "mail.mail_notification_light")
        self.assertIn("Expires in", str(code.body_html))
        self.assertNotIn("Please note that this code expires", str(code.body_html))
        self.assertEqual(code.subject, "OU20 login code")
        self.env.flush_all()
        self.env.cr.execute(
            "SELECT body_html->>'fr_FR' FROM mail_template WHERE id=%s",
            (code.id,),
        )
        self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")
