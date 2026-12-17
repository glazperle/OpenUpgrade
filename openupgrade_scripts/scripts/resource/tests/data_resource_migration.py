env = locals().get("env")
company = env["res.company"].create({"name": "OU20 resource company"})
company.partner_id.tz = "Asia/Tokyo"
company.resource_calendar_id.tz = "America/Chicago"


def calendar(name, attendances, **values):
    return env["resource.calendar"].create(
        {
            "name": name,
            "company_id": company.id,
            "attendance_ids": [
                (0, 0, dict(attendance, name=f"{name} {index}"))
                for index, attendance in enumerate(attendances)
            ],
            **values,
        }
    )


# week 0: Monday 8 hours and Wednesday 4 hours (no week type), week 1: Tuesday 8 hours
calendar(
    "OU20 two weeks",
    [
        {"dayofweek": "0", "hour_from": 8, "hour_to": 16, "week_type": "0"},
        {"dayofweek": "1", "hour_from": 9, "hour_to": 17, "week_type": "1"},
        {"dayofweek": "2", "hour_from": 8, "hour_to": 12},
    ],
    two_weeks_calendar=True,
)
calendar(
    "OU20 flexible",
    [{"dayofweek": "0", "hour_from": 8, "hour_to": 12}],
    schedule_type="flexible",
    hours_per_week=20,
    hours_per_day=4,
)
calendar(
    "OU20 duration",
    [{"dayofweek": "0", "hour_from": 8, "hour_to": 16, "day_period": "full_day"}],
    duration_based=True,
)
breaks = calendar(
    "OU20 breaks",
    [
        {"dayofweek": "0", "hour_from": 8, "hour_to": 12, "day_period": "morning"},
        {"dayofweek": "0", "hour_from": 12, "hour_to": 13, "day_period": "lunch"},
        {"dayofweek": "0", "hour_from": 13, "hour_to": 17, "day_period": "afternoon"},
        {"dayofweek": "0", "display_type": "line_section"},
    ],
)
# lines the ORM of v19 refuses: without hours, and with hours but no duration
env.cr.execute(
    """
    INSERT INTO resource_calendar_attendance (
        name, dayofweek, hour_from, hour_to, duration_hours, day_period, sequence,
        calendar_id
    )
    VALUES
        ('OU20 empty', '1', 0, 0, 0, 'morning', 10, %(calendar)s),
        ('OU20 no duration', '2', 9, 11, NULL, 'morning', 10, %(calendar)s)
    """,
    {"calendar": breaks.id},
)
env["resource.calendar.leaves"].create(
    [
        {
            "name": f"OU20 {time_type} leave",
            "calendar_id": breaks.id,
            # different days: with hr_holidays, public holidays must not overlap
            "date_from": f"2026-12-0{day} 08:00:00",
            "date_to": f"2026-12-0{day} 16:00:00",
            "time_type": time_type,
        }
        for day, time_type in ((1, "leave"), (2, "other"))
    ]
)
env["resource.resource"].create(
    {
        "name": "OU20 flexible resource",
        "calendar_id": False,
        "company_id": company.id,
        "tz": "Europe/Kiev",
    }
)
env.cr.commit()
