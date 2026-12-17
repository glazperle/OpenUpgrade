env = locals().get("env")
# a partner in a state of the localization
env["res.partner"].create(
    {
        "name": "OU20 BH partner",
        "country_id": env.ref("base.bh").id,
        "state_id": env.ref("l10n_bh.state_bh_3").id,
    }
)
env.cr.commit()
