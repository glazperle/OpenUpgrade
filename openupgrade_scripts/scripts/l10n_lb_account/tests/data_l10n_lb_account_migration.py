env = locals().get("env")
# a partner in a state of the localization
env["res.partner"].create(
    {
        "name": "OU20 LB partner",
        "country_id": env.ref("base.lb").id,
        "state_id": env.ref("l10n_lb_account.state_lb_02_ar").id,
    }
)
env.cr.commit()
