from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestPortalMigration(TransactionCase):
    def test_noupdate_changes(self):
        """
        Test that the noupdate changes are loaded: the share template is a source
        for posted messages
        """
        self.assertEqual(
            self.env.ref("portal.portal_share_template").technical_usage,
            "mail_post_source",
        )

    def test_new_portal_entries(self):
        """
        Test that the new noupdate portal entries are created by the update
        """
        self.assertTrue(self.env.ref("portal.portal_entry_base"))
        self.assertTrue(self.env.ref("portal.portal_entry_addresses"))

    def test_outdated_translations_deleted(self):
        """
        Test that the outdated translations of the texts changed by the noupdate
        changes are gone (the module's v20 translations are loaded after the
        migration script)
        """
        self.env.flush_all()
        for xml_id in ("portal.portal_share_template",):
            self.env.cr.execute(
                "SELECT arch_db->>'fr_FR' FROM ir_ui_view WHERE id=%s",
                (self.env.ref(xml_id).id,),
            )
            self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")
