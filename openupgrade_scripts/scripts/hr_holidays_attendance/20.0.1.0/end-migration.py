# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import defaultdict

from openupgradelib import openupgrade
from psycopg2 import sql

from odoo import fields

LEAVE_TYPE_COLUMN = openupgrade.get_legacy_name("leave_type_id")
LEAVE_TYPE_COPY_COLUMN = openupgrade.get_legacy_name("leave_type_copy_id")
# written by the post-migration of hr_attendance
RULE_MAP_TABLE = "openupgrade_legacy_20_0_hr_time_rule_map"
LINE_COLUMN = openupgrade.get_legacy_name("overtime_line_id")


def _deductible_types(env):
    """
    The work entry types of the v19 leave types that deducted extra hours without
    allocation: {type id: (country id, unit of measure)}, in the order of the leave
    types (active first, then by sequence)
    """
    join = f"lt.id=wet.{LEAVE_TYPE_COLUMN}"
    if openupgrade.column_exists(env.cr, "hr_work_entry_type", LEAVE_TYPE_COPY_COLUMN):
        # copies of a type without country for the companies of a country
        join = f"lt.id IN (wet.{LEAVE_TYPE_COLUMN}, wet.{LEAVE_TYPE_COPY_COLUMN})"
    env.cr.execute(
        f"""
        SELECT wet.id, wet.country_id, wet.unit_of_measure
        FROM hr_work_entry_type wet
        JOIN hr_leave_type lt ON {join}
        WHERE lt.overtime_deductible AND NOT lt.requires_allocation
        ORDER BY lt.active DESC, lt.sequence, lt.id, wet.id
        """
    )
    return {row[0]: (row[1], row[2]) for row in env.cr.fetchall()}


def _credit(env):
    """{employee id: (approved compensable extra hours, date of the first)}"""
    if not openupgrade.table_exists(env.cr, "hr_attendance_overtime_line"):
        return {}
    env.cr.execute(
        """
        SELECT employee_id, COALESCE(SUM(manual_duration), 0), MIN(date)
        FROM hr_attendance_overtime_line
        WHERE compensable_as_leave AND status='approved'
        GROUP BY employee_id
        """
    )
    return {row[0]: (row[1], row[2]) for row in env.cr.fetchall()}


def _allocated(env):
    """
    {employee id: hours} of the validated allocations of deducting types: v19 took
    them from the extra hours
    """
    env.cr.execute(
        """
        SELECT allocation.employee_id,
            COALESCE(SUM(allocation.number_of_hours_display), 0)
        FROM hr_leave_allocation allocation
        JOIN hr_leave_type lt ON lt.id=allocation.holiday_status_id
        WHERE lt.overtime_deductible AND allocation.state='validate'
        GROUP BY allocation.employee_id
        """
    )
    return dict(env.cr.fetchall())


def _taken(env, type_ids):
    """
    {employee id: {type id: (hours, days, first date)}} of the time off of the
    deducting types that is not refused or cancelled
    """
    env.cr.execute(
        """
        SELECT employee_id, work_entry_type_id, COALESCE(SUM(number_of_hours), 0),
            COALESCE(SUM(number_of_days), 0), MIN(request_date_from)
        FROM hr_leave
        WHERE work_entry_type_id IN %s AND state NOT IN ('refuse', 'cancel')
        GROUP BY employee_id, work_entry_type_id
        """,
        (tuple(type_ids),),
    )
    taken = defaultdict(dict)
    for employee_id, type_id, hours, days, date_from in env.cr.fetchall():
        taken[employee_id][type_id] = (hours, days, date_from)
    return taken


def _main_type(employee, types, taken):
    """
    The type for the extra hours left: the one the employee used most, else the
    first one of the country of the employee's company, else the first one
    """
    if taken:
        return max(taken, key=lambda type_id: taken[type_id][0])
    country_id = employee.company_id.country_id.id or None
    # a type of the company's country first: the company sees only these if any
    for wanted in (country_id, None):
        for type_id, (type_country_id, _unit) in types.items():
            if type_country_id == wanted:
                return type_id
    return next(iter(types))


def extra_hours_as_allocations(env):
    """
    v19 deducted time off of the types with 'Deduct Extra Hours' and no allocation
    from the approved extra hours marked compensable. v20 credits extra hours to
    allocations through time rules instead, so these types require an allocation.
    Each employee gets a validated allocation per such type: the time off taken on
    it, plus on the main type the extra hours left
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "hr_leave_type", "overtime_deductible"):
        return
    types = _deductible_types(env)
    if not types:
        return
    openupgrade.logged_query(
        cr,
        "UPDATE hr_work_entry_type SET requires_allocation=TRUE WHERE id IN %s",
        (tuple(types),),
    )
    env["hr.work.entry.type"].invalidate_model(["requires_allocation"])
    credit = _credit(env)
    allocated = _allocated(env)
    taken = _taken(env, types)
    today = fields.Date.context_today(env.user)
    vals_list = []
    for employee in (
        env["hr.employee"]
        .with_context(active_test=False)
        .browse(sorted(set(credit) | set(taken)))
    ):
        hours, first_date = credit.get(employee.id, (0.0, None))
        employee_taken = taken.get(employee.id, {})
        left = (
            hours
            - allocated.get(employee.id, 0.0)
            - sum(values[0] for values in employee_taken.values())
        )
        if left < 0:
            openupgrade.message(
                cr,
                "hr_holidays_attendance",
                "hr_leave",
                "number_of_hours",
                "Employee %s used %.2f extra hours more than approved in v19, the "
                "allocations cover the time off taken",
                employee.name,
                -left,
            )
        main_type = _main_type(employee, types, employee_taken)
        hours_per_day = employee._get_hours_per_day(today) or 8.0
        for type_id in types:
            type_hours, type_days, date_from = employee_taken.get(
                type_id, (0.0, 0.0, None)
            )
            extra = max(left, 0.0) if type_id == main_type else 0.0
            if not type_hours and not extra:
                continue
            vals = {
                "name": "Extra hours",
                "employee_id": employee.id,
                "work_entry_type_id": type_id,
                "date_from": min(filter(None, (first_date, date_from, today))),
            }
            if types[type_id][1] == "hour":
                vals["number_of_hours"] = type_hours + extra
            else:
                vals["number_of_days"] = type_days + extra / hours_per_day
            vals_list.append(vals)
    # import_file: no approval activities, the allocations are validated at once
    allocations = (
        env["hr.leave.allocation"]
        .with_context(
            tracking_disable=True,
            mail_notrack=True,
            mail_create_nolog=True,
            import_file=True,
        )
        .create(vals_list)
    )
    allocations._action_validate()


def report_pending_allocations(env):
    """
    Allocations of deducting types that wait for approval: v20 doesn't take their
    approval from the extra hours any more
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "hr_leave_type", "overtime_deductible"):
        return
    cr.execute(
        """
        SELECT allocation.id
        FROM hr_leave_allocation allocation
        JOIN hr_leave_type lt ON lt.id=allocation.holiday_status_id
        WHERE lt.overtime_deductible AND allocation.state IN ('confirm', 'validate1')
        """
    )
    for (allocation_id,) in cr.fetchall():
        openupgrade.message(
            cr,
            "hr_holidays_attendance",
            "hr_leave_allocation",
            "state",
            "Allocation %s waits for approval: in v19 its approval took the extra "
            "hours, in v20 it doesn't",
            allocation_id,
        )


def _type_of_country(types, country_id):
    """The first type of the country, else the first one without country"""
    for wanted in (country_id, None):
        for type_id, (type_country_id, _unit) in types.items():
            if type_country_id == wanted:
                return type_id
    return None


def compensable_time_rules(env):
    """
    v19 rules marked 'Give back as time off' made their extra hours deductible by
    the types deducting extra hours. The v20 time rules converted from them credit
    the extra hours to the type of the rule's country (as _main_type) at 100 %. A
    time rule standing for several v19 rules of which only some were compensable is
    reported
    """
    cr = env.cr
    if not (
        openupgrade.table_exists(cr, RULE_MAP_TABLE)
        and openupgrade.column_exists(
            cr, "hr_attendance_overtime_rule", "compensable_as_leave"
        )
        and openupgrade.column_exists(cr, "hr_leave_type", "overtime_deductible")
    ):
        return
    cr.execute(
        sql.SQL(
            """
            SELECT rule_map.time_rule_id,
                BOOL_AND(COALESCE(rule.compensable_as_leave, FALSE))
            FROM {} rule_map
            JOIN hr_attendance_overtime_rule rule
                ON rule.id = rule_map.overtime_rule_id
            GROUP BY rule_map.time_rule_id
            HAVING BOOL_OR(COALESCE(rule.compensable_as_leave, FALSE))
            """
        ).format(sql.Identifier(RULE_MAP_TABLE))
    )
    all_compensable = dict(cr.fetchall())
    rules = (
        env["hr.time.rule"]
        .with_context(active_test=False)
        .browse(list(all_compensable))
        .exists()
    )
    types = _deductible_types(env)
    for rule in rules.filtered(lambda rule: not rule.allocation_type_id):
        if not all_compensable[rule.id]:
            openupgrade.message(
                cr,
                "hr_holidays_attendance",
                "hr_time_rule",
                "allocation_type_id",
                "Time rule %s stands for v19 rules of which only some gave extra hours "
                "back as time off: set the type to allocate to if it should",
                rule.name,
            )
            continue
        country_id = (rule.country_id or rule.company_id.country_id).id or None
        type_id = _type_of_country(types, country_id)
        if not type_id:
            openupgrade.message(
                cr,
                "hr_holidays_attendance",
                "hr_time_rule",
                "allocation_type_id",
                "Time rule %s gave its extra hours back as time off in v19, but no "
                "type deducted extra hours without allocation: set the type to "
                "allocate to",
                rule.name,
            )
            continue
        rule.write({"allocation_type_id": type_id, "leave_compensation_rate": 1.0})
    env.flush_all()


def _holding_allocations(env, employees):
    """
    {(employee, type): allocation} of the validated allocations, open-ended first,
    and {employee: allocation} of the one of a deducting type with most days: the
    extra hours left went to the employee's main type (extra_hours_as_allocations)
    """
    by_type = {}
    main = {}
    deducting = set(_deductible_types(env))
    for allocation in (
        env["hr.leave.allocation"]
        .with_context(active_test=False)
        .search(
            [("employee_id", "in", employees.ids), ("state", "=", "validate")],
            order="date_to desc nulls first, id",
        )
    ):
        by_type.setdefault(
            (allocation.employee_id, allocation.work_entry_type_id), allocation
        )
        if allocation.work_entry_type_id.id in deducting and (
            allocation.employee_id not in main
            or allocation.number_of_days > main[allocation.employee_id].number_of_days
        ):
            main[allocation.employee_id] = allocation
    return by_type, main


def log_converted_overtime(env):
    """
    The overtime attendances hr_attendance made from compensable v19 lines are in
    the allocations made above. Log them as credited, as the time rules do: running
    the rules on them again then takes their share back before crediting it again.
    The log goes on the allocation of the rule's type, else on the one that got the
    extra hours left
    """
    cr = env.cr
    if not (
        openupgrade.column_exists(cr, "hr_attendance", LINE_COLUMN)
        and openupgrade.column_exists(
            cr, "hr_attendance_overtime_line", "compensable_as_leave"
        )
    ):
        return
    cr.execute(
        sql.SQL(
            """
            SELECT attendance.id
            FROM hr_attendance attendance
            JOIN hr_attendance_overtime_line line ON line.id = attendance.{}
            JOIN hr_time_rule rule ON rule.id = attendance.time_rule_id
            WHERE line.compensable_as_leave
                AND attendance.state = 'validated'
                AND rule.allocation_type_id IS NOT NULL
                AND rule.leave_compensation_rate > 0
            """
        ).format(sql.Identifier(LINE_COLUMN))
    )
    outputs = env["hr.attendance"].browse([row[0] for row in cr.fetchall()])
    if not outputs:
        return
    by_type, main = _holding_allocations(env, outputs.employee_id)
    log_vals = []
    for output in outputs:
        rule = output.time_rule_id
        employee = output.employee_id
        allocation = by_type.get((employee, rule.allocation_type_id)) or main.get(
            employee
        )
        if not allocation:
            openupgrade.message(
                cr,
                "hr_holidays_attendance",
                "hr_attendance",
                "time_rule_id",
                "Overtime attendance %s has no allocation to log its credit on",
                output.id,
            )
            continue
        hours_per_day = (
            employee._get_hours_per_day_batch(output.check_in.date()).get(employee.id)
            or 8.0
        )
        log_vals.append(
            {
                "res_model": "hr.attendance",
                "res_id": output.id,
                "allocation_id": allocation.id,
                "days": output.worked_hours
                * rule.leave_compensation_rate
                / hours_per_day,
            }
        )
    env["hr.time.rule.allocation.log"].create(log_vals)


@openupgrade.migrate()
def migrate(env, version):
    extra_hours_as_allocations(env)
    report_pending_allocations(env)
    compensable_time_rules(env)
    log_converted_overtime(env)
