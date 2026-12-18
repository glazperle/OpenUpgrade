# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from ast import literal_eval
from collections import defaultdict
from datetime import timedelta

from openupgradelib import openupgrade
from psycopg2 import sql

_obsolete_models = (
    "hr.attendance.overtime.line",
    "hr.attendance.overtime.rule",
    "hr.attendance.overtime.ruleset",
)

# v19 rules of the module data -> v20 time rules of the hr_work_entry data doing the
# same. On a non-working day or a public holiday the schedule is empty, so the
# employee schedule rule makes all worked time overtime, as the v19 non-working days
# rule did
_standard_rules = {
    "hr_attendance_overtime_employee_schedule_rule": (
        "hr_work_entry.hr_time_rule_employee_schedule"
    ),
    "hr_attendance_overtime_non_working_days_rule": (
        "hr_work_entry.hr_time_rule_employee_schedule"
    ),
    "hr_attendance_overtime_rule_1_ae": "hr_work_entry.hr_time_rule_l10n_ae_day_time",
    "hr_attendance_overtime_rule_2_ae": (
        "hr_work_entry.hr_time_rule_l10n_ae_night_time_1"
    ),
    "hr_attendance_overtime_rule_3_ae": (
        "hr_work_entry.hr_time_rule_l10n_ae_night_time_2"
    ),
    "hr_attendance_overtime_rule_4_ae": "hr_work_entry.hr_time_rule_l10n_ae_off_days",
}

# v19 overtime rule -> v20 time rules converted from it, read by hr_holidays_attendance
RULE_MAP_TABLE = "openupgrade_legacy_20_0_hr_time_rule_map"
# on hr_attendance: the v19 overtime line an overtime attendance was made from
LINE_COLUMN = openupgrade.get_legacy_name("overtime_line_id")

_weekdays = (
    "apply_monday",
    "apply_tuesday",
    "apply_wednesday",
    "apply_thursday",
    "apply_friday",
    "apply_saturday",
    "apply_sunday",
)


def _message(env, table, text, *args):
    openupgrade.message(env.cr, "hr_attendance", table, False, text, *args)


def hr_attendance_work_entry_type(env):
    """
    The column default gave all attendances the attendance type of the company of
    the superuser, use the one of the company of the employee
    """
    # the new stored compute of the companies must be done before reading the column
    env["res.company"].with_context(active_test=False).search([]).mapped(
        "attendance_work_entry_type_id"
    )
    env.flush_all()
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE hr_attendance ha
        SET work_entry_type_id = rc.attendance_work_entry_type_id
        FROM hr_employee he
        JOIN res_company rc ON rc.id = he.company_id
        WHERE he.id = ha.employee_id
            AND rc.attendance_work_entry_type_id IS NOT NULL
            AND ha.work_entry_type_id IS DISTINCT FROM rc.attendance_work_entry_type_id
        """,
    )


def _current_versions(env):
    """
    {employee id: (ruleset id, calendar id, company id)} of the version in force
    today, else the first one, as hr.employee._get_version
    """
    env.cr.execute(
        """
        SELECT hv.employee_id, hv.ruleset_id, hv.resource_calendar_id, he.company_id
        FROM hr_version hv
        JOIN hr_employee he ON he.id = hv.employee_id
        WHERE hv.active
        ORDER BY hv.employee_id,
            hv.date_version > CURRENT_DATE,
            CASE WHEN hv.date_version <= CURRENT_DATE THEN hv.date_version END DESC,
            hv.date_version
        """
    )
    result = {}
    for employee_id, ruleset_id, calendar_id, company_id in env.cr.fetchall():
        result.setdefault(employee_id, (ruleset_id, calendar_id, company_id))
    return result


def _calendar_weekdays(env, calendar_ids):
    """
    {calendar id: frozenset of the weekdays (0 = Monday) with working hours}; all
    days for flexible calendars, as v19 counted every day as a working day for them
    """
    result = {}
    if not calendar_ids:
        return result
    env.cr.execute(
        """
        SELECT rc.id, rc.flexible_hours, ARRAY_REMOVE(ARRAY_AGG(DISTINCT
            CASE WHEN COALESCE(att.display_type, '') = ''
                THEN att.dayofweek END), NULL)
        FROM resource_calendar rc
        LEFT JOIN resource_calendar_attendance att ON att.calendar_id = rc.id
        WHERE rc.id IN %s
        GROUP BY rc.id, rc.flexible_hours
        """,
        (tuple(calendar_ids),),
    )
    for calendar_id, flexible, days in env.cr.fetchall():
        result[calendar_id] = (
            frozenset(range(7)) if flexible else frozenset(int(day) for day in days)
        )
    return result


def _company_types(env, company_ids):
    """
    {company id: (attendance type id, overtime type id)}: the attendance type of the
    company, the overtime type of its country (same code as the generic one), else
    the generic one
    """
    generic_attendance = env.ref(
        "hr_work_entry.generic_work_entry_type_attendance", raise_if_not_found=False
    )
    generic_overtime = env.ref(
        "hr_work_entry.generic_work_entry_type_overtime", raise_if_not_found=False
    )
    result = {}
    for company in env["res.company"].browse(company_ids):
        overtime = generic_overtime
        if generic_overtime and company.country_id:
            overtime = (
                env["hr.work.entry.type"].search(
                    [
                        ("code", "=", generic_overtime.code),
                        ("country_id", "=", company.country_id.id),
                    ],
                    limit=1,
                )
                or generic_overtime
            )
        attendance = company.attendance_work_entry_type_id or generic_attendance
        result[company.id] = (attendance.id, overtime.id if overtime else False)
    result[None] = (
        generic_attendance.id if generic_attendance else False,
        generic_overtime.id if generic_overtime else False,
    )
    return result


def _custom_rules(env):
    """The v19 rules made by hand, with their ruleset, in the order of the ruleset"""
    env.cr.execute(
        """
        SELECT r.id, r.name, r.base_off, r.timing_type, r.timing_start, r.timing_stop,
            r.expected_hours_from_contract, r.expected_hours, r.quantity_period,
            r.employee_tolerance, r.employer_tolerance, r.amount_rate,
            r.resource_calendar_id, rs.id, rs.name, rs.active, rs.company_id,
            rs.country_id, rs.rate_combination_mode
        FROM hr_attendance_overtime_rule r
        JOIN hr_attendance_overtime_ruleset rs ON rs.id = r.ruleset_id
        WHERE NOT EXISTS (
            SELECT 1 FROM ir_model_data imd
            WHERE imd.module = 'hr_attendance'
                AND imd.model = 'hr.attendance.overtime.rule'
                AND imd.res_id = r.id
        )
        ORDER BY rs.id, r.amount_rate DESC, r.sequence, r.id
        """
    )
    keys = (
        "id",
        "name",
        "base_off",
        "timing_type",
        "timing_start",
        "timing_stop",
        "from_contract",
        "expected_hours",
        "quantity_period",
        "employee_tolerance",
        "employer_tolerance",
        "amount_rate",
        "calendar_id",
        "ruleset_id",
        "ruleset_name",
        "ruleset_active",
        "ruleset_company_id",
        "ruleset_country_id",
        "combination",
    )
    return [dict(zip(keys, row, strict=True)) for row in env.cr.fetchall()]


def _rule_vals(rule, sequence, employee_ids, company_id, types):
    """Values of the v20 time rule doing what the v19 rule did, None if v20 can't"""
    attendance_type_id, overtime_type_id = types
    vals = {
        "name": rule["name"],
        "description": "Converted from the v19 overtime ruleset "
        + rule["ruleset_name"],
        "sequence": sequence,
        # v19 still applied an archived ruleset set on a version
        "active": rule["ruleset_active"] or bool(employee_ids),
        "company_id": company_id,
        "employee_domain": str([("id", "in", sorted(employee_ids))]),
        "threshold_operator": "exceed",
        "employee_tolerance": rule["employee_tolerance"],
        "employer_tolerance": rule["employer_tolerance"],
        "condition_work_entry_type_ids": [(6, 0, [attendance_type_id])],
        "work_entry_type_id": overtime_type_id,
        "amount_rate": rule["amount_rate"],
    }
    if not company_id and rule["ruleset_country_id"]:
        vals["country_id"] = rule["ruleset_country_id"]
    if rule["base_off"] == "quantity":
        week = rule["quantity_period"] == "week"
        if rule["from_contract"]:
            vals["working_hours_mode"] = "schedule_week" if week else "schedule_day"
            vals["calendar_source"] = "employee"
        else:
            vals["working_hours_mode"] = "week" if week else "day"
            vals["expected_hours"] = rule["expected_hours"]
        return vals
    if rule["timing_type"] not in ("work_days", "non_work_days"):
        return None
    if not 0 <= rule["timing_start"] < rule["timing_stop"] <= 24:
        return None
    # all time in the window is overtime: no expected hours
    vals.update(
        {
            "working_hours_mode": "day",
            "expected_hours": 0.0,
            "timing_start": rule["timing_start"],
            "timing_stop": rule["timing_stop"],
        }
    )
    return vals


def convert_overtime_rules(env, versions):
    """
    Convert the v19 rules made by hand to v20 time rules, for the employees whose
    current version has their ruleset. Timing rules on working or non-working days
    follow the working days of the schedule of each employee in v19: one time rule
    per company and set of working days. Returns {(v19 rule id, employee id): v20
    rule} for the overtime lines
    """
    cr = env.cr
    cr.execute(
        sql.SQL(
            "CREATE TABLE IF NOT EXISTS {} "
            "(overtime_rule_id INTEGER, time_rule_id INTEGER)"
        ).format(sql.Identifier(RULE_MAP_TABLE))
    )
    employees_by_ruleset = defaultdict(list)
    for employee_id, (ruleset_id, _calendar, _company) in versions.items():
        if ruleset_id:
            employees_by_ruleset[ruleset_id].append(employee_id)
    rules = _custom_rules(env)
    company_ids = {company for _r, _c, company in versions.values() if company}
    company_ids |= {rule["ruleset_company_id"] for rule in rules} - {None}
    types = _company_types(env, company_ids)
    weekdays = _calendar_weekdays(
        env, {calendar for _r, calendar, _c in versions.values() if calendar}
    )
    mapping = {}
    sequence_by_ruleset = defaultdict(lambda: 100)
    TimeRule = env["hr.time.rule"].with_context(tracking_disable=True)
    for rule in rules:
        if rule["combination"] == "sum":
            _message(
                env,
                "hr_attendance_overtime_ruleset",
                "Overtime ruleset %s adds the rates of overlapping rules, v20 applies "
                "the rule of lowest sequence: the rule %s keeps its own rate",
                rule["ruleset_name"],
                rule["name"],
            )
        # employees by company and, for timing rules, by working days
        groups = defaultdict(list)
        for employee_id in employees_by_ruleset.get(rule["ruleset_id"], []):
            # v19 assigns rulesets across companies: the employee's own company
            _ruleset, calendar_id, company_id = versions[employee_id]
            days = (
                weekdays.get(calendar_id, frozenset(range(7)))
                if rule["base_off"] == "timing"
                else None
            )
            groups[company_id, days].append(employee_id)
        if not groups:
            groups[rule["ruleset_company_id"], None] = []
        sequence_by_ruleset[rule["ruleset_id"]] += 10
        for (company_id, days), employee_ids in groups.items():
            vals = _rule_vals(
                rule,
                sequence_by_ruleset[rule["ruleset_id"]],
                employee_ids,
                company_id,
                types.get(company_id, types[None]),
            )
            if vals is None:
                _message(
                    env,
                    "hr_attendance_overtime_rule",
                    "Overtime rule %s (id %s) of ruleset %s is not converted: v20 time "
                    "rules have no overtime outside a given schedule, when on time "
                    "off or with an empty hour window",
                    rule["name"],
                    rule["id"],
                    rule["ruleset_name"],
                )
                break
            if rule["base_off"] == "timing":
                work_days = days if days is not None else frozenset(range(7))
                on_work_days = rule["timing_type"] == "work_days"
                for weekday, field in enumerate(_weekdays):
                    vals[field] = (weekday in work_days) == on_work_days
                vals["apply_on_public_holidays"] = not on_work_days
                if not any(vals[field] for field in _weekdays) and on_work_days:
                    _message(
                        env,
                        "hr_attendance_overtime_rule",
                        "Overtime rule %s (id %s): the schedule of employees %s has "
                        "no working day, no time rule for them",
                        rule["name"],
                        rule["id"],
                        employee_ids,
                    )
                    continue
            time_rule = TimeRule.create(vals)
            cr.execute(
                sql.SQL("INSERT INTO {} VALUES (%s, %s)").format(
                    sql.Identifier(RULE_MAP_TABLE)
                ),
                (rule["id"], time_rule.id),
            )
            for employee_id in employee_ids:
                mapping[rule["id"], employee_id] = time_rule
    return mapping


# values of the v19 data rules, to find the ones changed by hand
_standard_rule_values = {
    "hr_attendance_overtime_employee_schedule_rule": {
        "base_off": "quantity",
        "expected_hours_from_contract": True,
        "quantity_period": "day",
        "amount_rate": 1.0,
    },
    "hr_attendance_overtime_non_working_days_rule": {
        "base_off": "timing",
        "timing_type": "non_work_days",
        "timing_start": 0.0,
        "timing_stop": 24.0,
        "amount_rate": 1.0,
    },
    "hr_attendance_overtime_rule_1_ae": {
        "base_off": "quantity",
        "expected_hours_from_contract": True,
        "quantity_period": "day",
        "amount_rate": 1.25,
    },
    "hr_attendance_overtime_rule_2_ae": {
        "base_off": "timing",
        "timing_type": "work_days",
        "timing_start": 22.0,
        "timing_stop": 24.0,
        "amount_rate": 1.5,
    },
    "hr_attendance_overtime_rule_3_ae": {
        "base_off": "timing",
        "timing_type": "work_days",
        "timing_start": 0.0,
        "timing_stop": 4.0,
        "amount_rate": 1.5,
    },
    "hr_attendance_overtime_rule_4_ae": {
        "base_off": "timing",
        "timing_type": "non_work_days",
        "timing_start": 0.0,
        "timing_stop": 24.0,
        "amount_rate": 1.5,
    },
}
_ae_time_rules = (
    "hr_work_entry.hr_time_rule_l10n_ae_day_time",
    "hr_work_entry.hr_time_rule_l10n_ae_night_time_1",
    "hr_work_entry.hr_time_rule_l10n_ae_night_time_2",
    "hr_work_entry.hr_time_rule_l10n_ae_off_days",
)


def _data_ids(env, model):
    """{xmlid name: id} of the v19 data records of hr_attendance of the model"""
    env.cr.execute(
        "SELECT name, res_id FROM ir_model_data WHERE module = 'hr_attendance' "
        "AND model = %s",
        (model,),
    )
    return dict(env.cr.fetchall())


def _exclude(time_rule, employee_ids):
    """Take the employees out of the time rule (fixed ids: new employees stay in)"""
    if not employee_ids:
        return
    domain = time_rule.employee_domain
    domain = [] if not domain or domain == "[]" else literal_eval(domain)
    time_rule.employee_domain = str(domain + [("id", "not in", sorted(employee_ids))])


def carry_changed_standard_rules(env):
    """
    The v19 data rules changed by hand: the employee schedule rule passes its
    values to its v20 counterpart, the others are reported
    """
    cr = env.cr
    rule_ids = _data_ids(env, "hr.attendance.overtime.rule")
    default_rule = env.ref(
        "hr_work_entry.hr_time_rule_employee_schedule", raise_if_not_found=False
    )
    if (
        default_rule
        and _data_ids(env, "hr.attendance.overtime.ruleset").get(
            "hr_attendance_default_ruleset"
        )
        and "hr_attendance_overtime_employee_schedule_rule" not in rule_ids
    ):
        _message(
            env,
            "hr_attendance_overtime_rule",
            "The employee schedule rule of the v19 default ruleset was deleted, but "
            "the employees of the ruleset keep the time rule %s: check it",
            default_rule.name,
        )
    for name, expected in _standard_rule_values.items():
        if name not in rule_ids:
            continue
        cr.execute(
            """
            SELECT base_off, timing_type, timing_start, timing_stop,
                expected_hours_from_contract, expected_hours, quantity_period,
                amount_rate, employee_tolerance, employer_tolerance
            FROM hr_attendance_overtime_rule WHERE id = %s
            """,
            (rule_ids[name],),
        )
        row = dict(
            zip(
                (
                    "base_off",
                    "timing_type",
                    "timing_start",
                    "timing_stop",
                    "expected_hours_from_contract",
                    "expected_hours",
                    "quantity_period",
                    "amount_rate",
                    "employee_tolerance",
                    "employer_tolerance",
                ),
                cr.fetchone(),
                strict=True,
            )
        )
        changed = [
            field
            for field, value in {
                **expected,
                "employee_tolerance": 0.0,
                "employer_tolerance": 0.0,
            }.items()
            if (row[field] or 0) != value and row[field] != value
        ]
        if expected.get("expected_hours_from_contract") is False or (
            expected["base_off"] == "quantity"
            and not row["expected_hours_from_contract"]
        ):
            changed.append("expected_hours")
        if not changed:
            continue
        if name == "hr_attendance_overtime_employee_schedule_rule" and default_rule:
            week = row["quantity_period"] == "week"
            vals = {
                "amount_rate": row["amount_rate"],
                "employee_tolerance": row["employee_tolerance"] or 0.0,
                "employer_tolerance": row["employer_tolerance"] or 0.0,
            }
            if row["expected_hours_from_contract"]:
                vals["working_hours_mode"] = "schedule_week" if week else "schedule_day"
            else:
                vals["working_hours_mode"] = "week" if week else "day"
                vals["expected_hours"] = row["expected_hours"]
            default_rule.write(vals)
            _message(
                env,
                "hr_attendance_overtime_rule",
                "The v19 rule %s was changed by hand (%s): its values are passed to "
                "the time rule %s",
                name,
                ", ".join(sorted(set(changed))),
                default_rule.name,
            )
            continue
        _message(
            env,
            "hr_attendance_overtime_rule",
            "The v19 rule %s was changed by hand (%s): its v20 counterpart keeps the "
            "values of the v20 data, check it",
            name,
            ", ".join(sorted(set(changed))),
        )


def restrict_standard_rules(env, versions):
    """
    The v19 data rulesets applied only to the employees whose current version has
    them. The v20 employee schedule rule keeps to the employees of the default
    ruleset: employees with another ruleset or without ruleset (they got no
    overtime in v19) leave it; new employees get it, as new v19 versions got the
    default ruleset. The attendance types of the countries of these companies join
    its condition, which lists the generic type only. The UAE time rules keep to the
    employees of the UAE ruleset
    """
    rulesets = _data_ids(env, "hr.attendance.overtime.ruleset")
    default_ruleset = rulesets.get("hr_attendance_default_ruleset")
    ae_ruleset = rulesets.get("l10n_ae_hr_attendance_overtime_ruleset")
    companies = env["res.company"].browse(
        {company_id for _r, _c, company_id in versions.values() if company_id}
    )
    country_of = {company.id: company.country_id.code for company in companies}
    default_rule = env.ref(
        "hr_work_entry.hr_time_rule_employee_schedule", raise_if_not_found=False
    )
    if default_rule:
        _exclude(
            default_rule,
            [
                employee_id
                for employee_id, (ruleset_id, _c, _co) in versions.items()
                if not default_ruleset or ruleset_id != default_ruleset
            ],
        )
        without_ruleset = sum(
            1 for ruleset, _c, _co in versions.values() if not ruleset
        )
        if without_ruleset:
            _message(
                env,
                "hr_version",
                "%s employees had no overtime ruleset in v19 (the field default was "
                "not applied to versions existing when hr_attendance was installed) "
                "and got no overtime: they stay out of the time rule %s; remove their "
                "ids from its employee domain to compute their overtime",
                without_ruleset,
                default_rule.name,
            )
        default_companies = {
            company_id
            for ruleset_id, _c, company_id in versions.values()
            if default_ruleset and ruleset_id == default_ruleset
        }
        for company in companies:
            attendance_type = company.attendance_work_entry_type_id
            if (
                not attendance_type
                or attendance_type in default_rule.condition_work_entry_type_ids
            ):
                continue
            if company.id in default_companies:
                default_rule.condition_work_entry_type_ids = [(4, attendance_type.id)]
                _message(
                    env,
                    "hr_time_rule",
                    "Time rule %s now also counts the attendance type %s of company "
                    "%s (country %s): its employees had the v19 default ruleset",
                    default_rule.name,
                    attendance_type.name,
                    company.name,
                    company.country_id.code or "-",
                )
            else:
                _message(
                    env,
                    "hr_time_rule",
                    "New employees of company %s get no overtime from time rule %s: "
                    "none of its employees had the v19 default ruleset, so its "
                    "attendance type %s is not in the condition",
                    company.name,
                    default_rule.name,
                    attendance_type.name,
                )
    ae_rules = env["hr.time.rule"]
    for xmlid in _ae_time_rules:
        ae_rules |= env.ref(xmlid, raise_if_not_found=False) or env["hr.time.rule"]
    for ae_rule in ae_rules:
        _exclude(
            ae_rule,
            [
                employee_id
                for employee_id, (ruleset_id, _c, company_id) in versions.items()
                if country_of.get(company_id) == "AE"
                and (not ae_ruleset or ruleset_id != ae_ruleset)
            ],
        )
    outside_ae = sum(
        1
        for ruleset_id, _c, company_id in versions.values()
        if ae_ruleset
        and ruleset_id == ae_ruleset
        and country_of.get(company_id) != "AE"
    )
    if outside_ae:
        _message(
            env,
            "hr_version",
            "%s employees outside the United Arab Emirates had the v19 UAE ruleset: "
            "the v20 UAE time rules apply to companies of that country only",
            outside_ae,
        )


def _standard_mapping(env):
    """{v19 rule id: v20 time rule} for the rules of the module data"""
    env.cr.execute(
        """
        SELECT name, res_id FROM ir_model_data
        WHERE module = 'hr_attendance' AND model = 'hr.attendance.overtime.rule'
        """
    )
    result = {}
    for name, res_id in env.cr.fetchall():
        time_rule = env.ref(_standard_rules.get(name, "-.-"), raise_if_not_found=False)
        if time_rule:
            result[res_id] = time_rule
            env.cr.execute(
                sql.SQL("INSERT INTO {} VALUES (%s, %s)").format(
                    sql.Identifier(RULE_MAP_TABLE)
                ),
                (res_id, time_rule.id),
            )
    return result


def _lines_by_attendance(env):
    """
    The decided v19 extra hours lines with positive hours, by validated attendance
    (v19 links them by employee and start), refused ones first, with their rules:
    the ones giving extra hours back as time off first (hr_holidays_attendance), then
    by rate
    """
    compensable_first = sql.SQL("")
    if openupgrade.column_exists(
        env.cr, "hr_attendance_overtime_rule", "compensable_as_leave"
    ):
        compensable_first = sql.SQL("COALESCE(r.compensable_as_leave, FALSE) DESC, ")
    env.cr.execute(
        sql.SQL(
            """
            SELECT ha.id, ol.id, ol.status, ol.manual_duration, ol.amount_rate, ARRAY(
                SELECT rel.hr_attendance_overtime_rule_id
                FROM hr_attendance_overtime_line_hr_attendance_overtime_rule_rel rel
                JOIN hr_attendance_overtime_rule r
                    ON r.id = rel.hr_attendance_overtime_rule_id
                WHERE rel.hr_attendance_overtime_line_id = ol.id
                ORDER BY {}r.amount_rate DESC, r.sequence, r.id
            )
            FROM hr_attendance_overtime_line ol
            JOIN hr_attendance ha
                ON ha.employee_id = ol.employee_id AND ha.check_in = ol.time_start
            WHERE ol.status IN ('approved', 'refused')
                AND ol.manual_duration > 0
                AND ha.state = 'validated'
                AND ha.check_out IS NOT NULL
            ORDER BY ha.id, ol.status = 'approved', ol.id
            """
        ).format(compensable_first)
    )
    result = defaultdict(list)
    for attendance_id, line_id, status, hours, rate, rule_ids in env.cr.fetchall():
        result[attendance_id].append((line_id, status, hours, rate, rule_ids))
    return result


def _cut_segments(source, lines, time_rule_of):
    """
    The segments (start, stop, line id, state, time rule) of the decided lines of a
    validated attendance, from its end: refused hours last, so that the source,
    when the extra hours cover it, takes an approved line if there is one. Returns
    them with the hours that did not fit into the attendance
    """
    span = (source.check_out - source.check_in).total_seconds() / 3600
    segments = []
    capped = 0.0
    cursor = source.check_out
    for line_id, status, line_hours, rate, rule_ids in lines:
        hours = min(line_hours, span)
        capped += line_hours - hours
        time_rule = time_rule_of(rule_ids, rate)
        if hours * 3600 < 1 or not time_rule:
            continue
        start = cursor - timedelta(hours=hours)
        state = "validated" if status == "approved" else "refused"
        segments.append((start, cursor, line_id, state, time_rule))
        span -= hours
        cursor = start
    return segments, capped


class _TimeRuleChooser:
    """
    The time rule of an overtime attendance: the one converted from a rule of its
    line that applies to the employee, else the employee's applying rule of closest
    rate, else (the employee's ruleset changed since) the line's own rule, noted in
    ``stale``
    """

    def __init__(self, mapping, standard, fallback, stale):
        self.mapping = mapping
        self.standard = standard
        self.fallback = fallback
        self.stale = stale
        self.applies = {}
        self.rules_by_employee = defaultdict(list)
        for (_rule_id, employee_id), time_rule in mapping.items():
            self.rules_by_employee[employee_id].append(time_rule)

    def applicable(self, time_rule, employee):
        key = time_rule, employee
        if key not in self.applies:
            self.applies[key] = bool(
                time_rule.active and time_rule._get_applicable_employees(employee)
            )
        return self.applies[key]

    def choose(self, rule_ids, rate, employee):
        own = [
            self.mapping.get((rule_id, employee.id)) or self.standard.get(rule_id)
            for rule_id in rule_ids
        ]
        applying = [rule for rule in own if rule and self.applicable(rule, employee)]
        if applying:
            return applying[0]
        others = [
            rule
            for rule in [*self.rules_by_employee[employee.id], self.fallback]
            if rule and self.applicable(rule, employee)
        ]
        if others:
            return min(others, key=lambda rule: abs(rule.amount_rate - (rate or 1.0)))
        kept = next((rule for rule in own if rule), None)
        if kept:
            self.stale.add(employee.id)
        return kept


def convert_overtime_lines(env, mapping):
    """
    v20 keeps the overtime of a validated attendance as attendances made by a time
    rule, cut from its end (hr.time.rule._apply_output). Each decided v19 extra
    hours line becomes such an attendance: approved lines validated (they make
    total_overtime), refused ones refused. The source keeps the rest; when the extra
    hours cover all of it, the source itself becomes the first one, as in v20. The
    time rule of an overtime attendance applies to its employee (else the rules run
    again on the source would drop it): the one converted from a rule of the line,
    else the employee's time rule with the rate closest to the line's
    """
    cr = env.cr
    standard = _standard_mapping(env)
    fallback = env.ref(
        "hr_work_entry.hr_time_rule_employee_schedule", raise_if_not_found=False
    )
    lines = _lines_by_attendance(env)
    openupgrade.logged_query(
        cr,
        sql.SQL("ALTER TABLE hr_attendance ADD COLUMN IF NOT EXISTS {} INTEGER").format(
            sql.Identifier(LINE_COLUMN)
        ),
    )
    if not lines:
        return
    Attendance = env["hr.attendance"].with_context(
        skip_time_rules=True, tracking_disable=True, mail_create_nolog=True
    )
    vals_list = []
    line_ids = []
    capped = breaks = 0.0
    stale = set()
    chooser = _TimeRuleChooser(mapping, standard, fallback, stale)
    for source in Attendance.browse(sorted(lines)):
        employee = source.employee_id

        def time_rule_of(rule_ids, rate, employee=employee):
            return chooser.choose(rule_ids, rate, employee)

        segments, source_capped = _cut_segments(source, lines[source.id], time_rule_of)
        capped += source_capped
        if not segments:
            continue
        rest = (segments[-1][0] - source.check_in).total_seconds() / 3600
        break_duration = source.break_duration or 0.0
        if rest * 3600 < 1:
            # the source is the first overtime attendance
            start, stop, line_id, state, time_rule = segments.pop()
            breaks += break_duration
            values = {
                "check_out": stop,
                "worked_hours": (stop - start).total_seconds() / 3600,
                "break_duration": 0.0,
                "time_rule_id": time_rule.id,
                "work_entry_type_id": (
                    time_rule.work_entry_type_id or source.work_entry_type_id
                ).id,
                "state": state,
                LINE_COLUMN: line_id,
            }
        else:
            # the extra hours of v19 may include the schedule break
            new_break = min(break_duration, rest)
            breaks += break_duration - new_break
            values = {
                "check_out": segments[-1][0],
                "worked_hours": rest - new_break,
                "break_duration": new_break,
            }
        # SQL: the ORM would run the checks and the time rules of a manual change
        cr.execute(
            sql.SQL("UPDATE hr_attendance SET {} WHERE id = %s").format(
                sql.SQL(", ").join(
                    sql.SQL("{} = %s").format(sql.Identifier(column))
                    for column in values
                )
            ),
            [*values.values(), source.id],
        )
        for start, stop, line_id, state, time_rule in segments:
            vals_list.append(
                {
                    "employee_id": employee.id,
                    "check_in": start,
                    "check_out": stop,
                    "work_entry_type_id": (
                        time_rule.work_entry_type_id or source.work_entry_type_id
                    ).id,
                    "time_rule_id": time_rule.id,
                    "source_attendance_id": source.id,
                    "state": state,
                }
            )
            line_ids.append(line_id)
    env["hr.attendance"].invalidate_model()
    outputs = Attendance.create(vals_list)
    for output, line_id in zip(outputs, line_ids, strict=True):
        cr.execute(
            sql.SQL("UPDATE hr_attendance SET {} = %s WHERE id = %s").format(
                sql.Identifier(LINE_COLUMN)
            ),
            (line_id, output.id),
        )
    if capped > 0.001:
        _message(
            env,
            "hr_attendance_overtime_line",
            "%.2f extra hours of v19 lines exceed the time of their attendance and "
            "are left out",
            capped,
        )
    if stale:
        _message(
            env,
            "hr_attendance",
            "Overtime attendances of %s employees keep the time rule of their v19 "
            "line, which no longer applies to them (their ruleset changed): running "
            "the rules on these attendances again drops that overtime",
            len(stale),
        )
    if breaks > 0.001:
        _message(
            env,
            "hr_attendance_overtime_line",
            "v19 counted %.2f hours of schedule breaks as extra hours: they are worked "
            "time of the overtime attendances now",
            breaks,
        )


def report_overtime_left(env):
    """The v19 extra hours that v20 has no overtime attendance for"""
    env.cr.execute(
        sql.SQL(
            """
            SELECT
                COALESCE(SUM(-ol.manual_duration) FILTER (
                    WHERE ol.manual_duration < 0
                ), 0),
                COALESCE(SUM(ol.manual_duration) FILTER (
                    WHERE ol.manual_duration > 0 AND converted.line_id IS NULL
                ), 0)
            FROM hr_attendance_overtime_line ol
            LEFT JOIN (
                SELECT DISTINCT {col} AS line_id
                FROM hr_attendance WHERE {col} IS NOT NULL
            ) converted ON converted.line_id = ol.id
            WHERE ol.status = 'approved'
            """
        ).format(col=sql.Identifier(LINE_COLUMN))
    )
    undertime, left = env.cr.fetchone()
    if undertime:
        _message(
            env,
            "hr_attendance_overtime_line",
            "%.2f hours of approved undertime of v19 are not deducted from the extra "
            "hours: v20 counts overtime attendances only, which cannot be negative",
            undertime,
        )
    if left > 0.001:
        _message(
            env,
            "hr_attendance_overtime_line",
            "%.2f approved extra hours of v19 have no overtime attendance: their "
            "attendance is deleted or waits for approval, or no time rule applies "
            "to the employee",
            left,
        )


def report_uncovered_attendance_types(env):
    """
    Companies that computed overtime in v19 but whose attendance type is in the
    condition of no active time rule (country types) compute none in v20
    """
    if not openupgrade.column_exists(env.cr, "hr_version", "ruleset_id"):
        return
    env.cr.execute(
        """
        SELECT rc.id, rc.name
        FROM res_company rc
        WHERE rc.attendance_work_entry_type_id IS NOT NULL
            AND EXISTS (
                SELECT 1 FROM hr_version hv
                WHERE hv.company_id = rc.id AND hv.ruleset_id IS NOT NULL
            )
            AND NOT EXISTS (
                SELECT 1
                FROM hr_time_rule_condition_work_entry_type_rel rel
                JOIN hr_time_rule htr ON htr.id = rel.hr_time_rule_id
                WHERE htr.active
                    AND rel.hr_work_entry_type_id = rc.attendance_work_entry_type_id
            )
        ORDER BY rc.id
        """
    )
    for company_id, name in env.cr.fetchall():
        _message(
            env,
            "res_company",
            "Company %s (id %s) computed overtime in v19, but no time rule applies to "
            "its attendance type: add the type to a time rule",
            name,
            company_id,
        )


def remove_obsolete_xmlids(env):
    """The records of the obsolete models stay in their tables, without xmlid"""
    openupgrade.logged_query(
        env.cr,
        """
        DELETE FROM ir_model_data
        WHERE module = 'hr_attendance' AND model IN %s
        """,
        (_obsolete_models,),
    )


@openupgrade.migrate()
def migrate(env, version):
    hr_attendance_work_entry_type(env)
    versions = _current_versions(env)
    mapping = convert_overtime_rules(env, versions)
    carry_changed_standard_rules(env)
    restrict_standard_rules(env, versions)
    convert_overtime_lines(env, mapping)
    report_overtime_left(env)
    report_uncovered_attendance_types(env)
    remove_obsolete_xmlids(env)
    env.flush_all()
