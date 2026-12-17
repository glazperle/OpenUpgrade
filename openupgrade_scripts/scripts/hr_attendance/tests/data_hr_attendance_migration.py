env = locals().get("env")
ruleset = env.ref("hr_attendance.hr_attendance_default_ruleset")
# changed by hand: v20 takes the tolerance over
env.ref("hr_attendance.hr_attendance_overtime_employee_schedule_rule").write(
    {"employer_tolerance": 0.1}
)
be_company = env["res.company"].create(
    {
        "name": "OU20 attendance company",
        "country_id": env.ref("base.be").id,
        "attendance_overtime_validation": "by_manager",
    }
)
us_company = env.ref("base.main_company")
employees = env["hr.employee"].create(
    [
        {"name": "OU20 attendance be", "company_id": be_company.id, "tz": "UTC"},
        {"name": "OU20 attendance us", "company_id": us_company.id, "tz": "UTC"},
    ]
)
# versions from the start of the year: the attendances fall into them
employees.version_ids.date_version = "2026-01-01"
employees.ruleset_id = ruleset
be_employee, us_employee = employees
attendances = env["hr.attendance"].create(
    [
        {
            # Wednesday, 11 hours: extra hours partly approved, partly refused below
            "employee_id": be_employee.id,
            "check_in": "2026-10-28 07:00:00",
            "check_out": "2026-10-28 18:00:00",
        },
        {
            # Monday, 11 hours: extra hours to approve
            "employee_id": be_employee.id,
            "check_in": "2026-11-02 07:00:00",
            "check_out": "2026-11-02 18:00:00",
        },
        {
            # Tuesday, 11 hours: extra hours refused below
            "employee_id": be_employee.id,
            "check_in": "2026-11-03 07:00:00",
            "check_out": "2026-11-03 18:00:00",
        },
        {
            # Monday, 11 hours: extra hours approved on their own
            "employee_id": us_employee.id,
            "check_in": "2026-11-02 07:00:00",
            "check_out": "2026-11-02 18:00:00",
        },
    ]
)
# Saturday: all of it is extra hours
saturday = env["hr.attendance"].create(
    {
        "employee_id": us_employee.id,
        "check_in": "2026-10-31 09:00:00",
        "check_out": "2026-10-31 12:00:00",
    }
)
mixed = attendances[0]
mixed.linked_overtime_ids.status = "approved"
env["hr.attendance.overtime.line"].create(
    {
        "employee_id": be_employee.id,
        "date": mixed.date,
        "time_start": mixed.check_in,
        "time_stop": "2026-10-28 07:30:00",
        "duration": 0.5,
        "status": "refused",
    }
)
mixed.invalidate_recordset(["linked_overtime_ids"])
env.add_to_compute(mixed._fields["overtime_status"], mixed)
attendances[2].action_refuse_overtime()
env["hr.attendance"].create(
    [
        {"employee_id": be_employee.id, "check_in": "2026-11-04 07:00:00"},
        {"employee_id": us_employee.id, "check_in": "2026-11-04 07:00:00"},
    ]
)
env.flush_all()
statuses = attendances.mapped("overtime_status")
if statuses != ["to_approve", "to_approve", "refused", "approved"]:
    raise ValueError(f"unexpected overtime status {statuses}")
env["ir.config_parameter"].set_param(
    "ou20.hr_attendance.worked_hours", str(attendances[1].worked_hours)
)
custom_ruleset = env["hr.attendance.overtime.ruleset"].create(
    {"name": "OU20 ruleset", "rate_combination_mode": "max"}
)
env["hr.attendance.overtime.rule"].create(
    [
        {
            "name": "OU20 weekly",
            "ruleset_id": custom_ruleset.id,
            "base_off": "quantity",
            "quantity_period": "week",
            "expected_hours_from_contract": False,
            "expected_hours": 30,
            "amount_rate": 1.25,
        },
        {
            "name": "OU20 night",
            "ruleset_id": custom_ruleset.id,
            "base_off": "timing",
            "timing_type": "work_days",
            "timing_start": 20,
            "timing_stop": 24,
            "amount_rate": 2.0,
        },
        {
            "name": "OU20 outside schedule",
            "ruleset_id": custom_ruleset.id,
            "base_off": "timing",
            "timing_type": "schedule",
            "resource_calendar_id": us_company.resource_calendar_id.id,
        },
    ]
)
custom_employee = env["hr.employee"].create(
    {"name": "OU20 attendance custom", "company_id": us_company.id, "tz": "UTC"}
)
custom_employee.version_ids.date_version = "2026-01-01"
custom_employee.ruleset_id = custom_ruleset
# Monday, 07:00-22:00: outside the schedule 07-08 and 17-22, at night 20-22
env["hr.attendance"].create(
    {
        "employee_id": custom_employee.id,
        "check_in": "2026-11-02 07:00:00",
        "check_out": "2026-11-02 22:00:00",
    }
)
# no ruleset (as versions existing when hr_attendance was installed): no overtime
none_employee = env["hr.employee"].create(
    {"name": "OU20 attendance none", "company_id": us_company.id, "tz": "UTC"}
)
none_employee.ruleset_id = False
# a company of the Emirates whose employee has the default ruleset, not the UAE one
# (country by SQL: the ORM would install the localization of the Emirates)
ae_company = env["res.company"].create({"name": "OU20 attendance ae"})
env.cr.execute(
    "UPDATE res_partner SET country_id = %s WHERE id = %s",
    (env.ref("base.ae").id, ae_company.partner_id.id),
)
ae_company.partner_id.invalidate_recordset(["country_id"])
ae_employee = env["hr.employee"].create(
    {"name": "OU20 attendance ae", "company_id": ae_company.id, "tz": "UTC"}
)
ae_employee.ruleset_id = ruleset
# archived, but still set on the version: v19 still applies it
custom_ruleset.active = False
env.flush_all()
if saturday.overtime_hours != 3.0:
    raise ValueError(f"unexpected extra hours on Saturday {saturday.overtime_hours}")
for employee in (us_employee, custom_employee):
    if not employee.total_overtime:
        raise ValueError(f"no extra hours for {employee.name}")
    env["ir.config_parameter"].set_param(
        f"ou20.hr_attendance.total_overtime.{employee.id}",
        str(employee.total_overtime),
    )
env.cr.commit()
