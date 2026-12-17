from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestMailGroupMigration(TransactionCase):
    def test_noupdate_changes(self):
        """Test that the mail group administrators are internal users"""
        self.assertIn(
            self.env.ref("base.group_user"),
            self.env.ref("mail_group.group_mail_group_manager").implied_ids,
        )

    def test_portal_administrator(self):
        """
        Test that a portal user leaves the mail group administrators, who are internal
        users in v20, and stays a portal user
        """
        user = self.env["res.users"].search(
            [("login", "=", "ou20_portal_mail_group_admin")]
        )
        self.assertTrue(user)
        self.assertNotIn(
            self.env.ref("mail_group.group_mail_group_manager"), user.all_group_ids
        )
        self.assertIn(self.env.ref("base.group_portal"), user.all_group_ids)
        self.assertNotIn(self.env.ref("base.group_user"), user.all_group_ids)

    def test_portal_administrator_by_group(self):
        """
        Test that a portal user who administered mail groups through another group
        leaves that group too, and stays a portal user
        """
        user = self.env["res.users"].search(
            [("login", "=", "ou20_portal_mail_group_admin_by_group")]
        )
        self.assertTrue(user, "test data missing")
        self.assertNotIn(
            self.env.ref("mail_group.group_mail_group_manager"), user.all_group_ids
        )
        self.assertIn(self.env.ref("base.group_portal"), user.all_group_ids)
        self.assertNotIn(self.env.ref("base.group_user"), user.all_group_ids)
