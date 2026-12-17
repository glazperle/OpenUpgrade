env = locals().get("env")
# a partner with a Bronnoysund number
env["res.partner"].create(
    {
        "name": "OU20 NO partner",
        "country_id": env.ref("base.no").id,
        "l10n_no_bronnoysund_number": "974760673",
    }
)
env.cr.commit()
