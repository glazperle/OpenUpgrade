env = locals().get("env")
# own company, so the data does not depend on the demo data
company = env["res.company"].search([("name", "=", "OU20 SA company")])
if not company:
    company = env["res.company"].create(
        {"name": "OU20 SA company", "country_id": env.ref("base.sa").id}
    )
    env["account.chart.template"].try_loading("sa", company, install_demo=False)
partner = env["res.partner"].create(
    {
        "name": "OU20 SA partner",
        "country_id": env.ref("base.sa").id,
        "l10n_sa_edi_additional_identification_scheme": "CRN",
        "l10n_sa_edi_additional_identification_number": "1010010000",
    }
)
# a tax with a ZATCA exemption reason
tax = env["account.tax"].search([("company_id", "=", company.id)], limit=1)
tax.l10n_sa_exemption_reason_code = "VATEX-SA-32"
env.cr.execute(
    "UPDATE account_tax SET ubl_cii_tax_exemption_reason_code = NULL WHERE id = %s",
    (tax.id,),
)
env["ir.config_parameter"].set_param("ou20.l10n_sa_edi.tax", str(tax.id))
# two invoices sent to ZATCA in v19: one accepted, one with a timeout
moves = (
    env["account.move"]
    .with_company(company)
    .create(
        [
            {
                "move_type": "out_invoice",
                "partner_id": partner.id,
                "invoice_line_ids": [
                    (0, 0, {"name": "OU20 line", "quantity": 1, "price_unit": 100})
                ],
            }
            for _i in range(2)
        ]
    )
)
edi_format = env.ref("l10n_sa_edi.edi_sa_zatca")
attachment = env["ir.attachment"].create(
    {
        "name": "OU20_zatca.xml",
        "raw": b"<Invoice/>",
        "res_model": "account.move",
        "res_id": moves[0].id,
    }
)
for move, (index, state) in zip(moves, [(7, "sent"), (8, "to_send")], strict=True):
    env.cr.execute(
        "UPDATE account_move SET l10n_sa_chain_index = %s, state = 'posted' "
        "WHERE id = %s",
        (index, move.id),
    )
    env.cr.execute(
        """
        INSERT INTO account_edi_document
            (move_id, edi_format_id, state, attachment_id, error, blocking_level)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            move.id,
            edi_format.id,
            state,
            attachment.id if state == "sent" else None,
            None if state == "sent" else "OU20 timeout",
            None if state == "sent" else "error",
        ),
    )
env["ir.config_parameter"].set_param(
    "ou20.l10n_sa_edi.moves", ",".join(map(str, moves.ids))
)
env.cr.commit()
