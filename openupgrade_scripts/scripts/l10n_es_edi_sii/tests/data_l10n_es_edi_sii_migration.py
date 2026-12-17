env = locals().get("env")
# an own Spanish company, the test database may have no demo data
company = env["res.company"].search([("name", "=", "OU20 ES company")], limit=1)
if not company:
    company = env["res.company"].create(
        {
            "name": "OU20 ES company",
            "country_id": env.ref("base.es").id,
            "vat": "ESB12345674",
        }
    )
    env["account.chart.template"].try_loading("es_pymes", company, install_demo=False)
partner = env["res.partner"].search([("name", "=", "OU20 ES customer")], limit=1)
if not partner:
    partner = env["res.partner"].create(
        {"name": "OU20 ES customer", "country_id": env.ref("base.es").id}
    )


def invoice(ref, move_type="out_invoice"):
    move = (
        env["account.move"]
        .with_company(company)
        .create(
            {
                "move_type": move_type,
                "partner_id": partner.id,
                "ref": ref,
                "invoice_date": "2026-11-02",
                "invoice_line_ids": [
                    (0, 0, {"name": "OU20 service", "quantity": 1, "price_unit": 100})
                ],
            }
        )
    )
    move.action_post()
    return move


# invoices sent to the SII, one to cancel there, and a registered one that was
# changed and waits to be sent again
sent = invoice("OU20 ES SII sent")
to_cancel = invoice("OU20 ES SII to cancel")
modified = invoice("OU20 ES SII modified")
# the company reports to the AEAT
company.l10n_es_sii_tax_agency = "aeat"
edi_format = env.ref("l10n_es_edi_sii.edi_es_sii")
for move, state, csv in (
    (sent, "sent", "OU20CSV1"),
    (to_cancel, "to_cancel", "OU20CSV2"),
    (modified, "to_send", "OU20CSV3"),
):
    move.l10n_es_edi_csv = csv
    document = move.edi_document_ids.filtered(lambda d: d.edi_format_id == edi_format)
    if not document:
        document = env["account.edi.document"].create(
            {"move_id": move.id, "edi_format_id": edi_format.id}
        )
    document.state = state
env.cr.commit()
