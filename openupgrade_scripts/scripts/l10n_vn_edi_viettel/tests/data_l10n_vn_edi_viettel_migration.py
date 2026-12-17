env = locals().get("env")
# own companies, so the data does not depend on the demo data
vn_company = env["res.company"].search([("name", "=", "OU20 VN company")])
if not vn_company:
    vn_company = env["res.company"].create(
        {"name": "OU20 VN company", "country_id": env.ref("base.vn").id}
    )
    env["account.chart.template"].try_loading("vn", vn_company, install_demo=False)
# a second Vietnamese company using the same symbol
other_company = env["res.company"].search([("name", "=", "OU20 VN other company")])
if not other_company:
    other_company = env["res.company"].create(
        {"name": "OU20 VN other company", "country_id": env.ref("base.vn").id}
    )
    env["account.chart.template"].try_loading("vn", other_company, install_demo=False)
template = env["l10n_vn_edi_viettel.sinvoice.template"].create(
    {"name": "1/OU20", "template_invoice_type": "1"}
)
symbol = env["l10n_vn_edi_viettel.sinvoice.symbol"].create(
    {"name": "K26TOU", "invoice_template_id": template.id}
)
partner = env["res.partner"].create(
    {"name": "OU20 VN partner", "country_id": env.ref("base.vn").id}
)
# the customer default of v19
partner.with_company(vn_company).l10n_vn_edi_symbol = symbol
moves = env["account.move"]
for company in (vn_company, vn_company, other_company):
    moves |= (
        env["account.move"]
        .with_company(company)
        .create(
            {
                "move_type": "out_invoice",
                "partner_id": partner.id,
                "invoice_line_ids": [
                    (0, 0, {"name": "OU20 line", "quantity": 1, "price_unit": 100})
                ],
            }
        )
    )
env.cr.execute(
    "UPDATE account_move SET l10n_vn_edi_invoice_symbol = %s WHERE id IN %s",
    (symbol.id, tuple(moves.ids)),
)
env.cr.execute(
    "UPDATE account_move SET l10n_vn_edi_invoice_state = 'canceled', "
    "l10n_vn_edi_invoice_transaction_id = 'OU20T', l10n_vn_edi_invoice_number = '7' "
    "WHERE id = %s",
    (moves[1].id,),
)
env["ir.config_parameter"].set_param(
    "ou20.l10n_vn_edi_viettel.moves", ",".join(map(str, moves.ids))
)
env.cr.commit()
