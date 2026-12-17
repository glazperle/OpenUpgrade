# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_added_fields = [
    (
        "attendance_validation",
        "res.company",
        "res_company",
        "selection",
        False,
        "hr_attendance",
    ),
    ("state", "hr.attendance", "hr_attendance", "selection", False, "hr_attendance"),
    (
        "break_duration",
        "hr.attendance",
        "hr_attendance",
        "float",
        "double precision",
        "hr_attendance",
    ),
    (
        "day_of_date",
        "hr.attendance",
        "hr_attendance",
        "selection",
        False,
        "hr_attendance",
    ),
]


def res_company_attendance_validation(env):
    """
    v19 asked a manager to approve the extra hours, v20 approves worked days: the
    overtime of an attendance is created when it is validated
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_company
        SET attendance_validation = CASE
            WHEN attendance_overtime_validation = 'by_manager' THEN 'manual_validation'
            ELSE 'no_validation'
        END
        """,
    )


def hr_attendance_state(env):
    """
    Attendances with an extra hours line still to approve wait for their
    validation (v19 links the lines by employee and start). Refused extra hours did
    not refuse the worked time. Open attendances get the state v20 gives to new ones
    of their company
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE hr_attendance ha
        SET state = CASE
            WHEN ha.check_out IS NULL AND rc.attendance_validation = 'no_validation'
                THEN 'validated'
            WHEN ha.check_out IS NULL THEN 'draft'
            WHEN EXISTS (
                SELECT 1 FROM hr_attendance_overtime_line ol
                WHERE ol.employee_id = ha.employee_id
                    AND ol.time_start = ha.check_in
                    AND ol.status = 'to_approve'
            ) THEN 'draft'
            ELSE 'validated'
        END
        FROM hr_employee he
        JOIN res_company rc ON rc.id = he.company_id
        WHERE he.id = ha.employee_id
        """,
    )
    # employee_id is required, but stay safe
    openupgrade.logged_query(
        env.cr, "UPDATE hr_attendance SET state = 'draft' WHERE state IS NULL"
    )


def hr_attendance_break_duration(env):
    """
    v19 took the breaks of the schedule out of the worked hours, v20 takes out
    break_duration only. Keep the time v19 did not count as break, so that a
    recompute keeps the worked hours and the time rules do not count it as overtime
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE hr_attendance
        SET break_duration = ROUND(
            (EXTRACT(EPOCH FROM check_out - check_in) / 3600 - worked_hours)::numeric, 6
        )
        WHERE check_out IS NOT NULL
            AND worked_hours IS NOT NULL
            AND EXTRACT(EPOCH FROM check_out - check_in) / 3600 - worked_hours
                > 1.0 / 3600
        """,
    )


def hr_attendance_day_of_date(env):
    """Weekday of the stored date, 0 for Monday, as the compute does"""
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE hr_attendance
        SET day_of_date = (EXTRACT(ISODOW FROM date)::int - 1)::varchar
        WHERE date IS NOT NULL
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.add_fields(env, _added_fields)
    res_company_attendance_validation(env)
    hr_attendance_state(env)
    hr_attendance_break_duration(env)
    hr_attendance_day_of_date(env)
