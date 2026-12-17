from odoo.tests import TransactionCase

from odoo.addons.openupgrade_framework import openupgrade_test


@openupgrade_test
class TestGoogleCalendarMigration(TransactionCase):
    def _primary_calendar_user(self, user):
        return user.primary_calendar_id.calendar_user_ids.filtered(
            lambda calendar_user: calendar_user.user_id == user
        )

    def test_sync_per_calendar(self):
        """
        Test that the primary calendar of a user who synchronized takes over
        the events sync token and is synchronized, and the token in the user
        settings, now for the calendar list, is empty
        """
        admin = self.env.ref("base.user_admin")
        stopped_user = self.env["res.users"].search(
            [("login", "=", "ou20_google_stopped")]
        )
        admin_calendar_user = self._primary_calendar_user(admin)
        stopped_calendar_user = self._primary_calendar_user(stopped_user)
        self.assertTrue(admin_calendar_user.google_sync_enabled)
        self.assertEqual(admin_calendar_user.google_sync_token, "OU20 admin sync token")
        self.assertEqual(
            stopped_calendar_user.google_sync_token, "OU20 stopped sync token"
        )
        self.assertTrue(stopped_user.google_synchronization_stopped)
        self.assertFalse(admin.res_users_settings_id.google_calendar_sync_token)
        self.assertEqual(
            admin.res_users_settings_id.google_calendar_rtoken, "OU20 refresh token"
        )

    def test_primary_calendars_synced(self):
        """Test that every primary calendar has the v20 default: synchronized"""
        self.assertFalse(
            self.env["calendar.user"].search(
                [("is_primary", "=", True), ("google_sync_enabled", "=", False)]
            )
        )
