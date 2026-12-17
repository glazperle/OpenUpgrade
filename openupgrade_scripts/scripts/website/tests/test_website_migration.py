from datetime import timedelta

from odoo import fields
from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestWebsiteMigration(TransactionCase):
    """Once all modules are loaded, the end-migration of website included"""

    test_tags = {"openupgrade", "post_install"}

    def setUp(self):
        super().setUp()
        ICP = self.env["ir.config_parameter"]
        stored = ICP.get_str("openupgrade_test_website.ids")
        self.assertTrue(stored, "test data missing")
        website_id, menu_id, later_id, earlier_id, view_id = (
            int(x) for x in stored.split(",")
        )
        self.website = self.env["website"].browse(website_id)
        self.menu = self.env["website.menu"].browse(menu_id)
        self.later = self.env["website.page"].browse(later_id)
        self.earlier = self.env["website.page"].browse(earlier_id)
        self.view = self.env["ir.ui.view"].browse(view_id)
        self.now = fields.Datetime.to_datetime(
            ICP.get_str("openupgrade_test_website.now")
        )

    def test_menu_url(self):
        """
        Test that a menu without page keeps its url and that a menu of a page
        follows its page
        """
        self.assertEqual(self.menu.url, "https://example.com/ou20")
        home = self.env["website.menu"].search(
            [("website_id", "=", self.website.id), ("page_id", "!=", False)],
            limit=1,
        )
        self.assertEqual(home.url, home.page_id.url)

    def test_social_links(self):
        """Test that the company gets the links of its website"""
        company = self.website.company_id
        self.assertEqual(company.social_github, "https://github.com/ou20")
        self.assertEqual(company.social_twitter, "https://x.com/ou20-website")

    def test_page_publish(self):
        """
        Test that a page published from a later date is scheduled, and that a
        page published in v19 keeps its date as publication date
        """
        self.assertFalse(self.later.is_published)
        self.assertEqual(self.later.publish_on, self.now + timedelta(days=30))
        self.assertTrue(self.earlier.is_published)
        self.assertFalse(self.earlier.publish_on)
        self.assertEqual(self.earlier.published_date, self.now - timedelta(days=10))

    def test_page_data(self):
        """Test that pages get the v20 visibility key and a stored name"""
        self.assertEqual(self.earlier.view_id.visibility, "public")
        self.assertEqual(self.earlier.name, "OU20 earlier")
        self.env.cr.execute(
            "SELECT 1 FROM ir_ui_view WHERE COALESCE(visibility, '') = '' LIMIT 1"
        )
        self.assertFalse(self.env.cr.fetchall())

    def test_qweb_t_esc(self):
        """Test that a website specific view no longer uses t-esc"""
        self.assertNotIn("t-esc", self.view.arch_db)
        self.assertIn('t-out="1 + 1"', self.view.arch_db)

    def test_social_route_links(self):
        """
        Test that links to the social route of v19 point to the link of the company
        """
        self.assertNotIn("/website/social/", self.view.arch_db)
        self.assertIn('href="https://github.com/ou20"', self.view.arch_db)

    def test_cookie_policy(self):
        """Test that the website links the cookie policy page v19 created"""
        self.assertTrue(self.website.cookies_bar)
        self.assertEqual(self.website.cookie_policy_id.url, "/cookie-policy")
        self.assertEqual(self.website.cookie_policy_id.website_id, self.website)
