from odoo import fields
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestEventMigration(TransactionCase):
    def test_event_begin_date(self):
        """
        Test that the stored start date of a registration is the start of its slot,
        else the start of its event
        """
        registrations = self.env["event.registration"].search(
            [("name", "in", ("OU20 slot attendee", "OU20 plain attendee"))]
        )
        by_name = {registration.name: registration for registration in registrations}
        self.assertEqual(
            by_name["OU20 slot attendee"].event_begin_date,
            fields.Datetime.to_datetime("2030-03-03 10:00:00"),
        )
        self.assertEqual(
            by_name["OU20 plain attendee"].event_begin_date,
            fields.Datetime.to_datetime("2030-04-01 09:00:00"),
        )
        self.assertEqual(
            self.env["event.registration"].search_count(
                [("event_begin_date", "=", False)]
            ),
            0,
        )

    def test_noupdate_changes(self):
        """
        Test that the default digest shows the registrations and the badge template
        uses the light layout
        """
        self.assertTrue(
            self.env.ref("digest.digest_digest_default").kpi_nbr_of_registrations
        )
        self.assertEqual(
            self.env.ref(
                "event.event_registration_mail_template_badge"
            ).email_layout_xmlid,
            "mail.mail_notification_light",
        )

    def test_templates_contact_address_inline(self):
        """
        Test that templates written by hand use the renamed venue field of the event
        and keep other fields
        """
        templates = self.env["mail.template"].search([("name", "like", "OU20 %venue")])
        by_name = {template.name: template for template in templates}
        self.assertEqual(
            by_name["OU20 event venue"].subject, "{{ object.contact_address_inline }}"
        )
        self.assertIn(
            "object.contact_address_inline", by_name["OU20 event venue"].body_html
        )
        self.assertEqual(
            by_name["OU20 registration venue"].subject,
            "{{ object.event_id.contact_address_inline }}",
        )
        self.assertIn(
            "object.partner_id.contact_address_inline",
            by_name["OU20 registration venue"].body_html,
        )
        if "sms.template" in self.env:
            sms = self.env["sms.template"].search(
                [("name", "=", "OU20 registration venue")]
            )
            self.assertEqual(
                sms.body, "See you at {{ object.event_id.contact_address_inline }}"
            )
        if "mailing.mailing" in self.env:
            mailing = self.env["mailing.mailing"].search(
                [("subject", "=", "OU20 venue mailing")]
            )
            self.assertIn("object.event_id.contact_address_inline", mailing.body_arch)
            self.assertIn("object.event_id.contact_address_inline", mailing.body_html)
