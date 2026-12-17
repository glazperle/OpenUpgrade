env = locals().get("env")
# an Australian company with its chart, remember its taxes with BAS tags
company = env["res.company"].create(
    {"name": "OU20 AU company", "country_id": env.ref("base.au").id}
)
env["account.chart.template"].try_loading("au", company, install_demo=False)
tags = env["account.account.tag"].search(
    [
        ("country_id.code", "=", "AU"),
        ("applicability", "=", "taxes"),
        ("name", "in", ["W4", "1C", "7A", "F1"]),
    ]
)
taxes = (
    env["account.tax.repartition.line"]
    .search([("tag_ids", "in", tags.ids), ("tax_id.company_id", "=", company.id)])
    .tax_id
)
env["ir.config_parameter"].set_param(
    "ou20.l10n_au.taxes", ",".join(map(str, taxes.ids))
)
# a bank account with a BSB
env["res.partner.bank"].create(
    {
        "acc_number": "OU20AU0001",
        "partner_id": env["res.partner"]
        .create({"name": "OU20 AU partner", "country_id": env.ref("base.au").id})
        .id,
        "aba_bsb": "123-456",
    }
)
env.cr.commit()
