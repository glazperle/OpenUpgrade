env = locals().get("env")
# a partner with a UEN
env["res.partner"].create(
    {
        "name": "OU20 SG partner",
        "country_id": env.ref("base.sg").id,
        "l10n_sg_unique_entity_number": "00192200M",
    }
)
env.cr.commit()
