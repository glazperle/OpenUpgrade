env = locals().get("env")
# own company, so the data does not depend on the demo data
company = env["res.company"].search([("name", "=", "OU20 MY company")])
if not company:
    company = env["res.company"].create(
        {"name": "OU20 MY company", "country_id": env.ref("base.my").id}
    )
    env["account.chart.template"].try_loading("my", company, install_demo=False)
partner = env["res.partner"].create(
    {"name": "OU20 MY partner", "country_id": env.ref("base.my").id}
)
invoice = (
    env["account.move"]
    .with_company(company)
    .create(
        {
            "move_type": "out_refund",
            "partner_id": partner.id,
            "invoice_line_ids": [
                (0, 0, {"name": "OU20 line", "quantity": 1, "price_unit": 100})
            ],
        }
    )
)
Document = env["myinvois.document"].with_company(company)
linked = Document.create(
    {
        "company_id": company.id,
        "currency_id": company.currency_id.id,
        "invoice_ids": [(6, 0, invoice.ids)],
    }
)
alone = Document.create(
    {"company_id": company.id, "currency_id": company.currency_id.id}
)
env["ir.config_parameter"].set_param(
    "ou20.l10n_my_edi.documents", f"{linked.id},{alone.id},{invoice.id}"
)
env.cr.commit()
