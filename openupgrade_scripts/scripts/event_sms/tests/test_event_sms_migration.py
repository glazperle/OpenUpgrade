from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestEventSmsMigration(TransactionCase):
    def test_reminder_template(self):
        """Test that the standard reminder uses the renamed venue field of the event"""
        template = self.env.ref("event_sms.sms_template_data_event_reminder")
        self.assertIn("object.event_id.contact_address_inline", template.body)
        self.assertNotIn("event_id.address_inline", template.body)
        self.env.flush_all()
        self.env.cr.execute(
            "SELECT body->>'fr_FR' FROM sms_template WHERE id = %s", (template.id,)
        )
        self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")
