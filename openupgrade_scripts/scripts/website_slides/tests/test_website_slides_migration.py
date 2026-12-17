from odoo import fields
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteSlidesMigration(TransactionCase):
    def setUp(self):
        super().setUp()
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_slides.ids"
        )
        self.assertTrue(stored, "test data missing")
        channel_id, slide_id, done_id, ongoing_id = (int(x) for x in stored.split(","))
        self.slide = self.env["slide.slide"].browse(slide_id)
        Membership = self.env["slide.channel.partner"].with_context(active_test=False)
        self.done = Membership.search(
            [("channel_id", "=", channel_id), ("partner_id", "=", done_id)]
        )
        self.ongoing = Membership.search(
            [("channel_id", "=", channel_id), ("partner_id", "=", ongoing_id)]
        )

    def test_published_date(self):
        """Test that the v19 date of publication is the published_date"""
        self.assertEqual(
            self.slide.published_date,
            fields.Datetime.to_datetime("2025-02-01 09:00:00"),
        )

    def test_completion_date(self):
        """
        Test that a completed course has the date its last content was
        completed, not the date of the migration, and an ongoing one none
        """
        self.assertEqual(self.done.member_status, "completed")
        self.assertEqual(
            self.done.completion_date,
            fields.Datetime.to_datetime("2025-03-01 10:00:00"),
        )
        self.assertFalse(self.ongoing.completion_date)

    def test_noupdate_changes(self):
        """
        Test that the noupdate changes are loaded, except the Google app key
        of the default website, which keeps the value of the user
        """
        self.assertEqual(
            self.env.ref(
                "website_slides.mail_template_channel_completed"
            ).email_layout_xmlid,
            "mail.mail_notification_light",
        )
        self.assertEqual(
            self.env.ref("base.default_website").website_slide_google_app_key,
            "OU20-app-key",
        )

    def test_published_date_of_records(self):
        """
        Test that published records got their creation date as published_date
        and unpublished ones none
        """
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_slides.published"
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
