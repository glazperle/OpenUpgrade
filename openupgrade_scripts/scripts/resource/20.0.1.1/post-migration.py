# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def resource_calendar_days_per_week(env):
    """
    v20 computes days_per_week only for fixed calendars, the user sets it on the
    others, and hours_per_day is hours_per_week / days_per_week. Without it, the
    next change of hours_per_week would empty hours_per_day. Fill it from the hours
    targets of flexible calendars, and for former two weeks calendars with the
    average of the two weeks like v19 did (their hours_per_week is already the
    average of the two weeks)
    """
    cr = env.cr
    openupgrade.logged_query(
        cr,
        """
        UPDATE resource_calendar
        SET days_per_week=ROUND((hours_per_week / hours_per_day)::numeric, 5)
        WHERE calendar_type='undefined'
        AND COALESCE(days_per_week, 0)=0
        AND hours_per_day > 0
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE resource_calendar
        SET days_per_week=attendances.days / 2.0
        FROM (
            SELECT calendar_id, count(DISTINCT date) AS days
            FROM resource_calendar_attendance
            WHERE recurrency AND recurrency_interval=2
            GROUP BY calendar_id
        ) attendances
        WHERE attendances.calendar_id=resource_calendar.id
        AND resource_calendar.calendar_type='variable'
        AND resource_calendar.two_weeks_calendar
        AND COALESCE(resource_calendar.days_per_week, 0)=0
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(env, "resource", "20.0.1.1/noupdate_changes.xml")
    resource_calendar_days_per_week(env)
