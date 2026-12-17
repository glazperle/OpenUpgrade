from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestGamificationMigration(TransactionCase):
    def test_noupdate_changes(self):
        """
        Test that the badge email gets the v20 layout, and that the outdated
        translation of its changed body is gone (the module's v20 translations are
        loaded after the migration script)
        """
        template = self.env.ref("gamification.email_template_badge_received")
        self.assertEqual(template.email_layout_xmlid, "mail.mail_notification_layout")
        self.env.flush_all()
        self.env.cr.execute(
            "SELECT body_html->>'fr_FR' FROM mail_template WHERE id = %s",
            (template.id,),
        )
        self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")
