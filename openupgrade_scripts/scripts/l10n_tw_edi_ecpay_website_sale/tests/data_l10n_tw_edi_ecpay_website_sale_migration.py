env = locals().get("env")
# a Taiwanese company and a sale order with the e-invoice carrier of the
# webshop
company = env["res.company"].create(
    {
        "name": "OU20 TW company",
        "country_id": env.ref("base.tw").id,
        "currency_id": env.ref("base.TWD").id,
    }
)
env["account.chart.template"].try_loading("tw", company, install_demo=False)
partner = env["res.partner"].create({"name": "OU20 TW customer"})
env["sale.order"].with_company(company).create(
    {
        "company_id": company.id,
        "partner_id": partner.id,
        "client_order_ref": "OU20 TW carrier",
        "l10n_tw_edi_carrier_type": "3",
        "l10n_tw_edi_carrier_number": "/ABC+123",
        "l10n_tw_edi_love_code": "168001",
    }
)
env.cr.commit()
