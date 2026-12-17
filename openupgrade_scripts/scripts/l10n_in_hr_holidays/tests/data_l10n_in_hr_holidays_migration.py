env = locals().get("env")
env["hr.leave.type"].create(
    {
        "name": "OU20 IN sandwich",
        "l10n_in_is_sandwich_leave": True,
        "l10n_in_is_limited_to_optional_days": True,
    }
)
env.cr.commit()
