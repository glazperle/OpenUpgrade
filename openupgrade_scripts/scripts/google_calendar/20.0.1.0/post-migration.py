# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def google_sync_per_calendar(env):
    """
    v19 synchronizes the primary Google calendar of a user, with the sync token
    in the user settings. v20 synchronizes calendars (calendar.calendar, new in
    calendar): switch and sync token per calendar user, while the token in the
    user settings now tracks the list of Google calendars.

    Users who authorized the synchronization get their primary calendar, which
    takes over the events sync token, so that the next sync goes on where v19
    stopped. Primary calendars that calendar created during the migration have
    no switch yet; v20 turns it on for every primary calendar. The old token is
    no token for the calendar list and is cleared.
    """
    cr = env.cr
    cr.execute(
        """
        SELECT s.user_id
        FROM res_users_settings s
        JOIN res_users u ON u.id = s.user_id
        WHERE NOT u.share
            AND (
                s.google_calendar_rtoken IS NOT NULL
                OR s.google_calendar_sync_token IS NOT NULL
            )
        ORDER BY s.user_id
        """
    )
    for (user_id,) in cr.fetchall():
        env["res.users"].browse(user_id).sudo()._find_or_create_primary_calendar()
    env.flush_all()
    openupgrade.logged_query(
        cr,
        """
        UPDATE calendar_user SET google_sync_enabled = TRUE
        WHERE is_primary AND google_sync_enabled IS NULL
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE calendar_user cu
        SET google_sync_token = s.google_calendar_sync_token
        FROM res_users_settings s
        WHERE s.user_id = cu.user_id
            AND cu.is_primary
            AND cu.google_sync_token IS NULL
            AND s.google_calendar_sync_token IS NOT NULL
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE res_users_settings SET google_calendar_sync_token = NULL
        WHERE google_calendar_sync_token IS NOT NULL
        """,
    )
    env["calendar.user"].invalidate_model(["google_sync_enabled", "google_sync_token"])
    env["res.users.settings"].invalidate_model(["google_calendar_sync_token"])


def report_missing_google_account_email(env):
    """
    v20 recognizes the Google calendars a user owns by the email of the Google
    account, which it only asks Google for when the user authorizes the
    synchronization. Users authorized in v19 keep their refresh token and are
    never asked again: until they stop and restart the synchronization, their
    other Google calendars are imported as 'writer' instead of 'owner'.
    """
    env.cr.execute(
        """
        SELECT s.user_id
        FROM res_users_settings s
        JOIN res_users u ON u.id = s.user_id
        WHERE NOT u.share
            AND s.google_calendar_rtoken IS NOT NULL
            AND s.google_account_email IS NULL
        ORDER BY s.user_id
        """
    )
    user_ids = [row[0] for row in env.cr.fetchall()]
    if user_ids:
        openupgrade.message(
            env.cr,
            "google_calendar",
            "res_users_settings",
            "google_account_email",
            "Users authorized in v19 should stop and restart the Google "
            "synchronization, so that Odoo learns their Google account and "
            "imports their own calendars as owner: %s",
            user_ids,
        )


@openupgrade.migrate()
def migrate(env, version):
    google_sync_per_calendar(env)
    report_missing_google_account_email(env)
