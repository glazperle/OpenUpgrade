# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

from odoo.modules.db import country_timezones

_added_columns = [
    ("res.company", "tz", "selection", None, "res_company"),
    ("resource.calendar", "calendar_type", "selection", None, "resource_calendar"),
] + [
    # dated, recurring attendances of variable calendars, with the v20 defaults
    (
        "resource.calendar.attendance",
        name,
        ttype,
        default,
        "resource_calendar_attendance",
    )
    for name, ttype, default in (
        ("date", "date", None),
        ("recurrency", "boolean", None),
        ("recurrency_type", "selection", "weeks"),
        ("recurrency_interval", "integer", 1),
        ("recurrency_end_type", "selection", "forever"),
        ("recurrency_count", "integer", 1),
        ("recurrency_until", "date", None),
    )
]

_renamed_fields = [
    ("resource.calendar.leaves", "resource_calendar_leaves", "time_type", "count_as"),
]

# timezones v20 doesn't offer anymore, the same mapping as for res.partner in base
_tz_mapping = [
    ("Europe/Kiev", "Europe/Kyiv"),
    ("Portugal", "Europe/Lisbon"),
    ("Poland", "Europe/Warsaw"),
]


def resource_tz_values(env):
    """
    The timezones of resources (and of the calendars, the source of the company's
    timezone) come from the same selection as the partners' ones
    """
    for table in ("resource_resource", "resource_calendar"):
        for old, new in _tz_mapping:
            openupgrade.logged_query(
                env.cr,
                sql.SQL("UPDATE {} SET tz=%s WHERE tz=%s").format(
                    sql.Identifier(table)
                ),
                (new, old),
            )


def res_company_tz(env):
    """
    res.company#tz was related to the company partner's timezone in v19, it is a
    stored field computed from the country in v20, and the calendars have no
    timezone anymore: v20 uses the company's one where v19 used the calendar's.
    Keep the partner's timezone, else take the default calendar's one, else the one
    of the country if it has only one, like v20 does, else UTC. Calendars whose
    timezone differs from their company's one are reported
    """
    cr = env.cr
    openupgrade.logged_query(
        cr,
        """
        UPDATE res_company
        SET tz=COALESCE(
            (
                SELECT res_partner.tz FROM res_partner
                WHERE res_partner.id=res_company.partner_id
            ),
            (
                SELECT resource_calendar.tz FROM resource_calendar
                WHERE resource_calendar.id=res_company.resource_calendar_id
            )
        )
        WHERE tz IS NULL
        """,
    )
    cr.execute(
        """
        SELECT res_company.id, res_country.code
        FROM res_company
        JOIN res_partner ON res_partner.id=res_company.partner_id
        JOIN res_country ON res_country.id=res_partner.country_id
        WHERE res_company.tz IS NULL
        """
    )
    timezones = country_timezones()
    for company_id, country_code in cr.fetchall():
        country_tz = timezones.get(country_code, [])
        if len(country_tz) == 1:
            openupgrade.logged_query(
                cr,
                "UPDATE res_company SET tz=%s WHERE id=%s",
                (country_tz[0], company_id),
            )
    openupgrade.logged_query(cr, "UPDATE res_company SET tz='UTC' WHERE tz IS NULL")
    cr.execute(
        """
        SELECT resource_calendar.id, resource_calendar.name, resource_calendar.tz,
            res_company.tz
        FROM resource_calendar
        JOIN res_company ON res_company.id=resource_calendar.company_id
        WHERE resource_calendar.tz IS DISTINCT FROM res_company.tz
        """
    )
    for calendar_id, name, calendar_tz, company_tz in cr.fetchall():
        openupgrade.message(
            cr,
            "resource",
            "resource_calendar",
            "tz",
            "Calendar %s (%s) had the timezone %s, it uses its company's one now: %s",
            calendar_id,
            name,
            calendar_tz,
            company_tz,
        )


def resource_calendar_calendar_type(env):
    """
    v19 schedule_type 'flexible' (or flexible_hours) is calendar_type 'undefined' in
    v20. Two weeks calendars become 'variable' calendars, whose attendances are
    dated and recurring (see resource_calendar_attendance_two_weeks). The other
    calendars are 'fixed'
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE resource_calendar
        SET calendar_type=CASE
            WHEN schedule_type='flexible' OR flexible_hours THEN 'undefined'
            WHEN two_weeks_calendar THEN 'variable'
            ELSE 'fixed'
        END
        WHERE calendar_type IS NULL
        """,
    )


def resource_calendar_attendance_cleanup(env):
    """
    v20 has no break lines (day_period 'lunch') and no section lines anymore, all
    remaining lines count as working time, and flexible calendars have no lines.
    Remove them. Lines with hours but without stored duration get it like v20
    computes it. Lines without duration and hours gave no working time in v19 and
    don't meet the duration constraint of v20: they are removed and reported
    """
    cr = env.cr
    openupgrade.logged_query(
        cr,
        """
        DELETE FROM resource_calendar_attendance
        WHERE day_period='lunch'
        OR display_type IS NOT NULL
        OR calendar_id IN (
            SELECT id FROM resource_calendar WHERE calendar_type='undefined'
        )
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE resource_calendar_attendance
        SET duration_hours=hour_to - hour_from
        WHERE COALESCE(duration_hours, 0) <= 0 AND hour_to > hour_from
        """,
    )
    cr.execute(
        """
        DELETE FROM resource_calendar_attendance
        WHERE COALESCE(duration_hours, 0) <= 0
        RETURNING calendar_id
        """
    )
    removed = [calendar_id for (calendar_id,) in cr.fetchall()]
    if removed:
        openupgrade.message(
            cr,
            "resource",
            "resource_calendar_attendance",
            "duration_hours",
            "Removed %s attendances without duration of the calendars %s",
            len(removed),
            sorted(set(removed)),
        )


def resource_calendar_attendance_duration_based(env):
    """
    v19 calendars based on duration stored hours centered around 12:00 on their
    attendances, v20 derives duration_based per attendance from empty hours: empty
    them and keep the duration
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE resource_calendar_attendance
        SET hour_from=0, hour_to=0
        FROM resource_calendar
        WHERE resource_calendar.id=resource_calendar_attendance.calendar_id
        AND resource_calendar.duration_based
        AND (
            resource_calendar_attendance.hour_from != 0
            OR resource_calendar_attendance.hour_to != 0
        )
        """,
    )


def resource_calendar_attendance_two_weeks(env):
    """
    v19 two weeks calendars took the lines of the first (week_type '0' or empty) or
    second (week_type '1') week depending on the parity of
    floor((date.toordinal() - 1) / 7), weeks counted from Monday 0001-01-01. v20
    has variable calendars with dated attendances recurring every two weeks: date
    each line in the first or second week from that Monday, as the v20 tests of two
    weeks calendars do. The recurrence never ends and starts early enough for all
    past dates.

    This runs before the ORM touches the calendars: v20 deletes the undated lines
    of variable calendars on every write and in a monthly cron
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE resource_calendar_attendance
        SET date=DATE '0001-01-01'
                + dayofweek::int + 7 * COALESCE(week_type, '0')::int,
            recurrency=TRUE,
            recurrency_type='weeks',
            recurrency_interval=2,
            recurrency_end_type='forever',
            recurrency_until=DATE '9999-12-31'
        FROM resource_calendar
        WHERE resource_calendar.id=resource_calendar_attendance.calendar_id
        AND resource_calendar.calendar_type='variable'
        AND resource_calendar_attendance.date IS NULL
        """,
    )


def _flexible_calendar(env, company_id):
    """
    A calendar of type 'undefined' without hours target of the company, created if
    there is none
    """
    cr = env.cr
    cr.execute(
        """
        SELECT id FROM resource_calendar
        WHERE calendar_type='undefined'
        AND company_id IS NOT DISTINCT FROM %s
        AND COALESCE(hours_per_week, 0)=0
        AND COALESCE(hours_per_day, 0)=0
        ORDER BY id LIMIT 1
        """,
        (company_id,),
    )
    row = cr.fetchone()
    if row:
        return row[0]
    # like v20, the full time of a company calendar is the default calendar's one
    cr.execute(
        """
        SELECT res_company.tz, resource_calendar.hours_per_week
        FROM res_company
        LEFT JOIN resource_calendar
            ON resource_calendar.id=res_company.resource_calendar_id
        WHERE res_company.id=%s
        """,
        (company_id,),
    )
    tz, full_time = cr.fetchone() or (None, None)
    cr.execute(
        """
        INSERT INTO resource_calendar (
            name, company_id, active, calendar_type, schedule_type, flexible_hours,
            hours_per_day, hours_per_week, full_time_required_hours, tz,
            create_uid, write_uid, create_date, write_date
        )
        VALUES (
            'Fully Flexible', %s, TRUE, 'undefined', 'flexible', TRUE,
            0, 0, %s, %s, 1, 1, now(), now()
        )
        RETURNING id
        """,
        (company_id, full_time or 0, tz or "UTC"),
    )
    return cr.fetchone()[0]


def resource_resource_calendar_id(env):
    """
    Resources without calendar were fully flexible in v19, in v20 the calendar is
    required and a calendar of type 'undefined' without hours target means fully
    flexible: use one per company
    """
    env.cr.execute(
        "SELECT DISTINCT company_id FROM resource_resource WHERE calendar_id IS NULL"
    )
    for (company_id,) in env.cr.fetchall():
        openupgrade.logged_query(
            env.cr,
            """
            UPDATE resource_resource SET calendar_id=%s
            WHERE calendar_id IS NULL AND company_id IS NOT DISTINCT FROM %s
            """,
            (_flexible_calendar(env, company_id), company_id),
        )


def resource_calendar_leaves_count_as(env):
    """
    resource.calendar.leaves#time_type is count_as in v20, with the same meaning:
    leaves of type 'other' count as working time
    """
    openupgrade.rename_fields(env, _renamed_fields)
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE resource_calendar_leaves
        SET count_as=CASE count_as
            WHEN 'leave' THEN 'absence' WHEN 'other' THEN 'working_time'
        END
        WHERE count_as IN ('leave', 'other')
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.add_columns(env, _added_columns)
    resource_tz_values(env)
    res_company_tz(env)
    resource_calendar_calendar_type(env)
    resource_calendar_attendance_cleanup(env)
    resource_calendar_attendance_duration_based(env)
    resource_calendar_attendance_two_weeks(env)
    resource_resource_calendar_id(env)
    resource_calendar_leaves_count_as(env)
