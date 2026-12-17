from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteEventTrackMigration(TransactionCase):
    def test_noupdate_changes(self):
        """Test that the noupdate changes of the mail templates are loaded"""
        self.assertEqual(
            self.env.ref(
                "website_event_track.mail_template_data_track_confirmation"
            ).email_layout_xmlid,
            "mail.mail_notification_light",
        )

    def test_location_display_default(self):
        """Test that the new required option is filled on existing events"""
        events = self.env["event.event"].search([])
        self.assertTrue(events)
        self.assertTrue(all(events.mapped("location_display_upcoming_track_count")))

    def test_published_date_of_records(self):
        """
        Test that published records got their creation date as published_date
        and unpublished ones none
        """
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_event_track.published"
        )
        self.assertTrue(stored, "test data missing")
        for item in stored.split(";"):
            model, published_id, hidden_id = item.split(":")
            Model = self.env[model].with_context(active_test=False)
            published = Model.browse(int(published_id))
            self.assertTrue(published.is_published, model)
            self.assertEqual(published.published_date, published.create_date, model)
            hidden = Model.browse(int(hidden_id))
            self.assertFalse(hidden.is_published, model)
            self.assertFalse(hidden.published_date, model)
