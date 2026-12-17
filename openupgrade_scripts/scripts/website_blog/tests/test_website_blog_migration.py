from odoo import fields
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteBlogMigration(TransactionCase):
    def setUp(self):
        super().setUp()
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_blog.ids"
        )
        self.assertTrue(stored, "test data missing")
        created_id, scheduled_id, self.post_date, self.future = stored.split(",")
        Post = self.env["blog.post"].with_context(active_test=False)
        self.created = Post.browse(int(created_id))
        self.scheduled = Post.browse(int(scheduled_id))

    def test_published_date(self):
        """
        Test that a post published without published_date gets the date v19
        showed (post_date, here its creation date)
        """
        self.assertTrue(self.created.is_published)
        self.assertEqual(
            self.created.published_date.replace(microsecond=0),
            fields.Datetime.to_datetime(self.post_date),
        )

    def test_scheduled_post(self):
        """
        Test that a post published with a future date is scheduled for that
        date, unpublished until then, and keeps its published_date
        """
        future = fields.Datetime.to_datetime(self.future)
        self.assertFalse(self.scheduled.is_published)
        self.assertEqual(self.scheduled.publish_on, future)
        self.assertEqual(self.scheduled.published_date, future)
        cron = self.env.ref("website.ir_cron_publish_scheduled_pages")
        self.assertTrue(
            self.env["ir.cron.trigger"].search_count(
                [("cron_id", "=", cron.id), ("call_at", "<=", future)]
            )
        )

    def test_cover_images(self):
        """
        Test that covers and contents point to the webp images of v20, and that
        the cover of the default blog, changed from the v19 data, stays
        """
        self.assertIn(
            "/website_blog/static/src/img/cover_3.webp", self.created.cover_properties
        )
        self.assertIn('"opacity": "0.2"', self.created.cover_properties)
        self.assertIn(
            "/website_blog/static/src/img/content_1_1.webp", self.created.content
        )
        default_blog = self.env.ref("website_blog.blog_blog_1")
        self.assertNotIn(".jpg", default_blog.cover_properties)
        self.assertNotIn(".jpeg", default_blog.cover_properties)

    def test_designer_blog_manager(self):
        """Test that a website designer keeps managing the blogs (Blog Manager)"""
        user = self.env["res.users"].search([("login", "=", "ou20_blog_designer")])
        self.assertTrue(user, "test data missing")
        self.assertIn(
            self.env.ref("website_blog.group_website_blog_manager"), user.all_group_ids
        )
