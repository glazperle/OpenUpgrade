env = locals().get("env")
# a Hungarian company with a branch, and invoices of both with the v19
# rounding method
company = env["res.company"].create(
    {
        "name": "OU20 HU company",
        "country_id": env.ref("base.hu").id,
        "currency_id": env.ref("base.HUF").id,
    }
)
env["account.chart.template"].try_loading("hu", company, install_demo=False)
branch = env["res.company"].create({"name": "OU20 HU branch", "parent_id": company.id})
partner = env["res.partner"].create({"name": "OU20 HU customer"})
rounding = env.ref("l10n_hu_edi.cash_rounding_1_huf")
for ref in ("OU20 HU rounding", "OU20 HU branch"):
    env["account.move"].with_company(company).create(
        {
            "move_type": "out_invoice",
            "ref": ref,
            "partner_id": partner.id,
            "invoice_cash_rounding_id": rounding.id,
            "invoice_line_ids": [
                (0, 0, {"name": "OU20", "quantity": 1, "price_unit": 100.4})
            ],
        }
    )
env.cr.commit()
# the second draft invoice belongs to the branch (no journal setup needed)
env.cr.execute(
    "UPDATE account_move SET company_id=%s WHERE ref='OU20 HU branch'", (branch.id,)
)
env.cr.execute(
    """
    UPDATE account_move_line SET company_id=%s
    WHERE move_id IN (SELECT id FROM account_move WHERE ref='OU20 HU branch')
    """,
    (branch.id,),
)
env.cr.commit()
