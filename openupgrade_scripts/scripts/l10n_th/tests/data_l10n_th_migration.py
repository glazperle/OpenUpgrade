env = locals().get("env")
# a Thai company with its chart, remember its taxes with the withholding tags
company = env["res.company"].create(
    {"name": "OU20 TH company", "country_id": env.ref("base.th").id}
)
env["account.chart.template"].try_loading("th", company, install_demo=False)
tags = env["account.account.tag"].search(
    [
        ("country_id.code", "=", "TH"),
        ("applicability", "=", "taxes"),
        ("name", "in", ["PND3", "PND53", "Income PND3", "Income PND53"]),
    ]
)
taxes = (
    env["account.tax.repartition.line"]
    .search([("tag_ids", "in", tags.ids), ("tax_id.company_id", "=", company.id)])
    .tax_id
)
env["ir.config_parameter"].set_param(
    "ou20.l10n_th.taxes", ",".join(map(str, taxes.ids))
)
env.cr.commit()
