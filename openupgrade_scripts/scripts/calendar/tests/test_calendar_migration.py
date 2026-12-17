from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestCalendarMigration(TransactionCase):
    def test_default_privacy(self):
        """
        Test that the user's default privacy moves to the primary calendar
        """
        user = self.env["res.users"].search([("login", "=", "ou20_calendar_user")])
        self.assertTrue(user, "test data missing")
        self.assertEqual(
            user.primary_calendar_id.calendar_default_privacy, "confidential"
        )

    def test_noupdate_changes(self):
        """
        Test that the noupdate changes of the templates are loaded and the
        outdated translation of the changed body is gone (the module's v20
        translations are loaded after the migration script)
        """
        template = self.env.ref("calendar.calendar_template_meeting_update")
        self.assertIn("Add to calendar", str(template.body_html))
        self.env.flush_all()
        self.env.cr.execute(
            "SELECT body_html->>'fr_FR' FROM mail_template WHERE id=%s",
            (template.id,),
        )
        self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")
        self.assertEqual(
            self.env.ref("calendar.calendar_template_delete_event").subject,
            "Canceled event: {{ object.name }}",
        )

    def test_menu_groups_v19_dropped(self):
        """
        Test that the employee group of v19 is removed from the calendar menu and
        that a group added by hand stays
        """
        menu = self.env.ref("calendar.mail_menu_calendar")
        self.assertNotIn(self.env.ref("base.group_user"), menu.group_ids)
        self.assertIn(self.env.ref("base.group_user_regular"), menu.group_ids)
        hand_added = self.env["res.groups"].search(
            [("name", "=", "OU20 hand-added calendar menu group")]
        )
        self.assertTrue(hand_added, "test data missing")
        self.assertIn(hand_added, menu.group_ids)

    def test_unchecked_filter_inactive(self):
        """
        Test that an attendee filter unchecked in v19 is inactive, as active tells
        whether the filter is checked in v20
        """
        stored = self.env["ir.config_parameter"].get_str(
            "openupgrade_test_calendar.filter_ids"
        )
        self.assertTrue(stored, "test data of the calendar filters missing")
        checked, unchecked = (
            self.env["calendar.filters"]
            .with_context(active_test=False)
            .browse(int(x) for x in stored.split(","))
        )
        self.assertTrue(checked.active)
        self.assertFalse(unchecked.active)

    def test_outdated_translations_deleted(self):
        """
        Test that the outdated translations of the texts changed by the noupdate
        changes are gone (the module's v20 translations are loaded after the
        migration script)
        """
        self.env.flush_all()
        for xml_id in ("calendar.subtype_invitation",):
            self.env.cr.execute(
                "SELECT name->>'fr_FR' FROM mail_message_subtype WHERE id=%s",
                (self.env.ref(xml_id).id,),
            )
            self.assertNotIn("OU20 translation", self.env.cr.fetchone()[0] or "")
