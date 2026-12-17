env = locals().get("env")
# a Slovenian company with its chart and a journal item that carries one of
# the obsolete tags
company = env["res.company"].create(
    {"name": "OU20 SI company", "country_id": env.ref("base.si").id}
)
env["account.chart.template"].try_loading("si", company, install_demo=False)
journal = env["account.journal"].search(
    [("company_id", "=", company.id), ("type", "=", "general")], limit=1
)
accounts = env["account.account"].search(
    [("company_ids", "in", company.id), ("account_type", "=", "expense")], limit=2
)
move = (
    env["account.move"]
    .with_company(company)
    .create(
        {
            "move_type": "entry",
            "journal_id": journal.id,
            "date": "2026-11-02",
            "line_ids": [
                (0, 0, {"name": "OU20 SI", "account_id": accounts[0].id, "debit": 10}),
                (0, 0, {"name": "OU20 SI", "account_id": accounts[1].id, "credit": 10}),
            ],
        }
    )
)
move.action_post()
tag = env.ref("l10n_si.account_account_tag_l10n_si_rp_A4")
line = move.line_ids[0]
env.cr.execute(
    """
    INSERT INTO account_account_tag_account_move_line_rel
        (account_move_line_id, account_account_tag_id)
    VALUES (%s, %s) ON CONFLICT DO NOTHING
    """,
    (line.id, tag.id),
)
env["ir.config_parameter"].set_param("ou20.l10n_si.line", str(line.id))
env.cr.commit()
