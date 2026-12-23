from datetime import date

env = locals().get("env")
employee = env["hr.employee"].create({"name": "OU20 overtime employee"})
env["hr.attendance.overtime.line"].create(
    [
        {
            "employee_id": employee.id,
            "date": date(2031, 2, day),
            "duration": hours,
            "manual_duration": hours,
            "status": status,
            "compensable_as_leave": compensable,
        }
        for day, hours, status, compensable in (
            (3, 3.0, "approved", True),
            (4, 2.0, "approved", True),
            (5, 10.0, "approved", True),
            (6, 4.0, "approved", False),
            (7, 1.0, "to_approve", True),
        )
    ]
)
compensation = env["hr.leave.type"].create(
    {
        "name": "OU20 compensation",
        "requires_allocation": False,
        "overtime_deductible": True,
        "request_unit": "day",
    }
)
env["hr.leave"].create(
    [
        {
            "employee_id": employee.id,
            "holiday_status_id": env.ref("hr_holidays.holiday_status_extra_hours").id,
            "request_date_from": date(2031, 3, 17),
            "request_date_to": date(2031, 3, 17),
            "request_hour_from": 9,
            "request_hour_to": 11,
            "notes": "OU20 extra hours",
        },
        {
            "employee_id": employee.id,
            "holiday_status_id": compensation.id,
            "request_date_from": date(2031, 3, 18),
            "request_date_to": date(2031, 3, 18),
            "notes": "OU20 compensation day",
        },
    ]
)
env["ir.exports"].create(
    {
        "name": "OU20 attendance report export",
        "resource": "hr.leave.attendance.report",
        "export_fields": [(0, 0, {"name": "leave_type_names"})],
    }
)
env.cr.commit()
