from datetime import date

from odoo import Command

env = locals().get("env")
leave_type = env["hr.leave.type"]
custom = leave_type.create(
    {
        "name": "OU20 custom",
        "requires_allocation": False,
        "leave_validation_type": "manager",
        "request_unit": "hour",
        "color": 7,
        "sequence": 42,
    }
)
env["ir.attachment"].create(
    {
        "name": "OU20 note",
        "res_model": "hr.leave.type",
        "res_id": custom.id,
        "raw": b"x",
    }
)
half = leave_type.create(
    {"name": "OU20 half", "requires_allocation": False, "request_unit": "half_day"}
)
leave_type.create(
    {"name": "OU20 archived", "requires_allocation": False}
).active = False
paid = env.ref("hr_holidays.leave_type_paid_time_off")
if "work_entry_type_id" in leave_type._fields:
    # more leave types on the work entry type of Paid Time Off: one of the company's
    # country (the default) and one for all countries like Paid Time Off
    leave_type.create(
        [
            {
                "name": name,
                "requires_allocation": False,
                "work_entry_type_id": paid.work_entry_type_id.id,
                **values,
            }
            for name, values in (
                ("OU20 shared", {}),
                ("OU20 shared global", {"country_id": False}),
            )
        ]
    )

employee = env.ref("hr.employee_admin")
leaves = env["hr.leave"].create(
    [
        {
            "employee_id": employee.id,
            "holiday_status_id": half.id,
            "request_date_from": date(2031, 3, 3),
            "request_date_to": date(2031, 3, 3),
            "request_date_from_period": "pm",
            "request_date_to_period": "pm",
            "notes": "OU20 afternoon",
        },
        {
            "employee_id": employee.id,
            "holiday_status_id": half.id,
            "request_date_from": date(2031, 3, 4),
            "request_date_to": date(2031, 3, 4),
            "request_date_from_period": "am",
            "request_date_to_period": "pm",
            "notes": "OU20 whole day",
        },
        {
            "employee_id": employee.id,
            "holiday_status_id": custom.id,
            "request_date_from": date(2031, 3, 5),
            "request_date_to": date(2031, 3, 5),
            "request_hour_from": 9,
            "request_hour_to": 11,
            "notes": "OU20 hours",
        },
        {
            "employee_id": employee.id,
            "holiday_status_id": custom.id,
            "request_date_from": date(2031, 3, 10),
            "request_date_to": date(2031, 3, 12),
            "notes": "OU20 days",
        },
    ]
)

plan = env["hr.leave.accrual.plan"].create(
    {
        "name": "OU20 plan",
        "time_off_type_id": paid.id,
        "level_ids": [(0, 0, {"added_value": 1, "frequency": "monthly"})],
    }
)
env.cr.execute(
    "UPDATE hr_leave_accrual_level SET postpone_max_days=5 WHERE accrual_plan_id=%s",
    (plan.id,),
)
allocation = env["hr.leave.allocation"].create(
    {
        "name": "OU20 accrual",
        "employee_id": employee.id,
        "holiday_status_id": paid.id,
        "allocation_type": "accrual",
        "accrual_plan_id": plan.id,
        "date_from": date(2030, 1, 1),
    }
)
# a plan without time off type, used by allocations of two types
any_plan = env["hr.leave.accrual.plan"].create(
    {
        "name": "OU20 any plan",
        "level_ids": [(0, 0, {"added_value": 1, "frequency": "monthly"})],
    }
)
env["hr.leave.allocation"].create(
    [
        {
            "name": f"OU20 any plan {leave_type.name}",
            "employee_id": employee.id,
            "holiday_status_id": leave_type.id,
            "allocation_type": "accrual",
            "accrual_plan_id": any_plan.id,
            "date_from": date(2030, 1, 1),
        }
        for leave_type in (paid, env.ref("hr_holidays.leave_type_compensatory_days"))
    ]
)
# a company of another country with time types of its own in v20 (Belgium)
be_company = env["res.company"].create(
    {"name": "OU20 BE company", "country_id": env.ref("base.be").id}
)
be_employee = env["hr.employee"].create(
    {"name": "OU20 BE employee", "company_id": be_company.id}
)
be_allocation = (
    env["hr.leave.allocation"]
    .with_company(be_company)
    .create(
        {
            "name": "OU20 BE allocation",
            "employee_id": be_employee.id,
            "holiday_status_id": paid.id,
            "number_of_days": 10,
            "date_from": date(2026, 1, 1),
        }
    )
)
env.flush_all()
env.cr.execute(
    "UPDATE hr_leave_allocation SET state='validate' WHERE id=%s", (be_allocation.id,)
)
env.invalidate_all()
be_leave = (
    env["hr.leave"]
    .with_company(be_company)
    .create(
        {
            "employee_id": be_employee.id,
            "holiday_status_id": paid.id,
            "request_date_from": date(2027, 1, 5),
            "request_date_to": date(2027, 1, 5),
            "notes": "OU20 BE day",
        }
    )
)
env.flush_all()
env.cr.execute("UPDATE hr_leave SET state='validate' WHERE id=%s", (be_leave.id,))
env.flush_all()
env.cr.execute(
    """
    UPDATE hr_leave_allocation SET lastcall='2030-03-01', actual_lastcall='2030-03-15',
        nextcall='2030-04-01', yearly_accrued_amount=2.5, expiring_carryover_days=1.5
    WHERE id=%s
    """,
    (allocation.id,),
)
# internal and portal users: v20 gives the time off permissions to a new group
env["res.users"].create(
    [
        {
            "name": name,
            "login": login,
            "email": f"{login}@example.com",
            "group_ids": [Command.set([env.ref(group).id])],
        }
        for name, login, group in (
            ("OU20 internal user", "ou20_hr_holidays_internal", "base.group_user"),
            ("OU20 portal user", "ou20_hr_holidays_portal", "base.group_portal"),
        )
    ]
)
# an approved time off, which has a leave in the resource calendar
approved_type = leave_type.create(
    {
        "name": "OU20 approved",
        "requires_allocation": False,
        "leave_validation_type": "no_validation",
    }
)
env["hr.leave"].create(
    {
        "employee_id": employee.id,
        "holiday_status_id": approved_type.id,
        "request_date_from": date(2031, 5, 12),
        "request_date_to": date(2031, 5, 13),
        "notes": "OU20 calendar",
    }
)
# saved filters and an export template naming the fields of the leave types
env["ir.filters"].create(
    [
        {
            "name": f"OU20 {model}",
            "model_id": model,
            "user_ids": False,
            "domain": f"[('{field}', '=', {approved_type.id})]",
            "context": f"{{'group_by': ['{field}']}}",
        }
        for model, field in (
            ("hr.leave", "holiday_status_id"),
            ("hr.leave.allocation", "holiday_status_id"),
            ("hr.leave.employee.type.report", "leave_type"),
            ("hr.leave.report", "holiday_status_id"),
            ("hr.leave.report.calendar", "holiday_status_id"),
        )
    ]
)
env["ir.exports"].create(
    {
        "name": "OU20 time off export",
        "resource": "hr.leave.report",
        "export_fields": [Command.create({"name": "holiday_status_id"})],
    }
)
env.flush_all()
env.cr.commit()
