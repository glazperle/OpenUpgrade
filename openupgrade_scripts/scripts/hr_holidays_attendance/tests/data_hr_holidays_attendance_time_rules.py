env = locals().get("env")
company = env["res.company"].create({"name": "OU20 compensation company"})
ruleset = env["hr.attendance.overtime.ruleset"].create(
    {"name": "OU20 compensable ruleset", "company_id": company.id}
)
env["hr.attendance.overtime.rule"].create(
    {
        "name": "OU20 compensable evening",
        "ruleset_id": ruleset.id,
        "base_off": "timing",
        "timing_type": "work_days",
        "timing_start": 18,
        "timing_stop": 24,
        "compensable_as_leave": True,
    }
)
employee = env["hr.employee"].create(
    {"name": "OU20 compensable employee", "company_id": company.id, "tz": "UTC"}
)
employee.version_ids.date_version = "2026-01-01"
employee.ruleset_id = ruleset
# Monday, 08:00-20:00: 2 extra hours in the evening, given back as time off
attendance = env["hr.attendance"].create(
    {
        "employee_id": employee.id,
        "check_in": "2026-11-09 08:00:00",
        "check_out": "2026-11-09 20:00:00",
    }
)
env.flush_all()
lines = attendance.linked_overtime_ids
if lines.mapped("status") != ["approved"] or lines.manual_duration != 2.0:
    raise ValueError(f"unexpected extra hours {lines.read(['status', 'duration'])}")
if not lines.compensable_as_leave:
    raise ValueError("the extra hours are not compensable")
env.cr.commit()
