env = locals().get("env")
company = env["res.company"].create(
    {"name": "OU20 IN company", "country_id": env.ref("base.in").id}
)
env["account.chart.template"].try_loading("in", company, install_demo=False)
group = env["account.tax.group"].search([("company_id", "=", company.id)], limit=1)
env["account.tax"].create(
    [
        {
            "name": f"OU20 IN {tax_type}",
            "type_tax_use": "none",
            "amount": -1,
            "company_id": company.id,
            "country_id": env.ref("base.in").id,
            "tax_group_id": group.id,
            "l10n_in_tax_type": tax_type,
        }
        for tax_type in ("tds_sale", "tds_purchase")
    ]
)
env.flush_all()
env.cr.execute(
    """
    UPDATE res_company
    SET l10n_in_is_gst_registered = TRUE,
        l10n_in_withholding_account_id = (
            SELECT id FROM account_account
            WHERE code_store->>%(company)s IS NOT NULL
            ORDER BY id LIMIT 1
        )
    WHERE id = %(company_id)s
    """,
    {"company": str(company.id), "company_id": company.id},
)
# a legacy GSTR section of v18 on a journal item of the company
accounts = env["account.account"].search(
    [("company_ids", "in", company.id), ("account_type", "=", "expense")], limit=2
)
journal = env["account.journal"].search(
    [("company_id", "=", company.id), ("type", "=", "general")], limit=1
)
move = (
    env["account.move"]
    .with_company(company)
    .create(
        {
            "move_type": "entry",
            "journal_id": journal.id,
            "line_ids": [
                (0, 0, {"account_id": accounts[0].id, "debit": 10.0}),
                (0, 0, {"account_id": accounts[-1].id, "credit": 10.0}),
            ],
        }
    )
)
env.flush_all()
line = move.line_ids[0]
env.cr.execute(
    "UPDATE account_move_line SET l10n_in_gstr_section = 'purchase_b2c_regular' "
    "WHERE id = %s",
    (line.id,),
)
env["ir.config_parameter"].set_param("ou20.l10n_in.line", str(line.id))
env.cr.commit()
