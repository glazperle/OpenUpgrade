env = locals().get("env")
# a partner in a state of the localization
env["res.partner"].create(
    {
        "name": "OU20 OM partner",
        "country_id": env.ref("base.om").id,
        "state_id": env.ref("l10n_om.state_om_02").id,
    }
)
env.cr.commit()
