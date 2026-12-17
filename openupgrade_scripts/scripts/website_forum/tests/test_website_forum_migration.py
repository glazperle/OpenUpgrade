from odoo import fields
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteForumMigration(TransactionCase):
    def setUp(self):
        super().setUp()
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_website_forum.ids"
        )
        self.assertTrue(stored, "test data missing")
        ids = [int(x) for x in stored.split(",")]
        post_id, tag_id, partner_id, self.comment_id, self.note_id, self.uid_id = ids
        self.post = self.env["forum.post"].sudo().browse(post_id)
        self.tag = self.env["forum.tag"].sudo().browse(tag_id)
        self.partner = self.env["res.partner"].browse(partner_id)

    def test_comments(self):
        """
        Test that the comment of a post is a forum.post.comment with its
        creator, and that an internal note is no comment
        """
        comment = self.post.comment_ids.filtered(lambda c: "OU20 comment" in c.body)
        self.assertEqual(len(comment), 1)
        self.assertEqual(comment.create_uid.id, self.uid_id)
        self.assertFalse(self.env["mail.message"].browse(self.comment_id).exists())
        self.assertFalse(
            self.post.comment_ids.filtered(lambda c: "OU20 internal note" in c.body)
        )
        self.assertTrue(self.env["mail.message"].browse(self.note_id).exists())

    def test_followers(self):
        """Test that the followers of posts and tags are their follower_ids"""
        self.assertIn(self.partner, self.post.follower_ids)
        self.assertIn(self.partner, self.tag.follower_ids)
        self.assertFalse(
            self.env["mail.followers"].search_count(
                [("res_model", "in", ("forum.post", "forum.tag"))]
            )
        )

    def test_write_date_content(self):
        """
        Test that the date of the last content change is the v19 date of the
        last change
        """
        self.assertEqual(
            self.post.write_date_content,
            fields.Datetime.to_datetime("2025-04-04 12:00:00"),
        )
