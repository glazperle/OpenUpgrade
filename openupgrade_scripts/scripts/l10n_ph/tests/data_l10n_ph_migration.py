env = locals().get("env")


def ph_company(name):
    """own company, so the data does not depend on the demo data"""
    company = env["res.company"].search([("name", "=", name)])
    if not company:
        company = env["res.company"].create(
            {"name": name, "country_id": env.ref("base.ph").id}
        )
        env["account.chart.template"].try_loading("ph", company, install_demo=False)
    return company


company = ph_company("OU20 PH company")
# the RDO, set on the company partner in v19
company.partner_id.l10n_ph_rdo = "050"
# no VAT on the sales: default sales tax exempt, no invoice
exempt = ph_company("OU20 PH exempt company")
exempt.account_sale_tax_id = (
    env["account.chart.template"].with_company(exempt).ref("l10n_ph_tax_sale_0_exempt")
)
# default sales tax exempt, but a posted invoice with VAT
invoiced = ph_company("OU20 PH invoiced company")
chart = env["account.chart.template"].with_company(invoiced)
invoiced.account_sale_tax_id = chart.ref("l10n_ph_tax_sale_0_exempt")
customer = env["res.partner"].create({"name": "OU20 PH customer"})
invoice = (
    env["account.move"]
    .with_company(invoiced)
    .create(
        {
            "move_type": "out_invoice",
            "partner_id": customer.id,
            "invoice_line_ids": [
                (
                    0,
                    0,
                    {
                        "name": "OU20 line",
                        "quantity": 1,
                        "price_unit": 100,
                        "tax_ids": [(6, 0, chart.ref("l10n_ph_tax_sale_12").ids)],
                    },
                )
            ],
        }
    )
)
invoice.action_post()
# branches share the TIN and the taxes of their main company: branches
# without sales of the registered and of the exempt company, and a group whose
# main company is exempt while its branch sells with VAT
for name, parent in [
    ("OU20 PH branch", company),
    ("OU20 PH exempt branch", exempt),
]:
    if not env["res.company"].search([("name", "=", name)]):
        env["res.company"].create(
            {"name": name, "parent_id": parent.id, "country_id": env.ref("base.ph").id}
        )
group = ph_company("OU20 PH group company")
group_chart = env["account.chart.template"].with_company(group)
group.account_sale_tax_id = group_chart.ref("l10n_ph_tax_sale_0_exempt")
selling_branch = env["res.company"].search(
    [("name", "=", "OU20 PH selling branch")]
) or env["res.company"].create(
    {
        "name": "OU20 PH selling branch",
        "parent_id": group.id,
        "country_id": env.ref("base.ph").id,
    }
)
# the chart sets the receivable account of the main company only
customer.with_company(
    selling_branch
).property_account_receivable_id = customer.with_company(
    group
).property_account_receivable_id
branch_invoice = (
    env["account.move"]
    .with_company(selling_branch)
    .create(
        {
            "move_type": "out_invoice",
            "partner_id": customer.id,
            "invoice_line_ids": [
                (
                    0,
                    0,
                    {
                        "name": "OU20 line",
                        "quantity": 1,
                        "price_unit": 100,
                        "tax_ids": [(6, 0, group_chart.ref("l10n_ph_tax_sale_12").ids)],
                    },
                )
            ],
        }
    )
)
branch_invoice.action_post()
# name parts kept by hand in v19
env["res.partner"].create(
    [
        {
            "name": "OU20 Juan Miguel dela Cruz",
            "first_name": "Juan",
            "middle_name": "Santos",
            "last_name": "dela Cruz",
        },
        {
            # the same parts as the split of v20
            "name": "OU20 Jose Rizal",
            "first_name": "OU20",
            "middle_name": "Jose",
            "last_name": "Rizal",
        },
    ]
)
env.cr.commit()
