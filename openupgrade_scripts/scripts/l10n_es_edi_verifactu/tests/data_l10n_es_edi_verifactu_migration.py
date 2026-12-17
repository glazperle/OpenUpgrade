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


# a refund with a refund reason and an export with a regime key
refund = invoice("OU20 ES Veri*Factu refund", "out_refund")
export = invoice("OU20 ES Veri*Factu export")
env.cr.execute(
    "UPDATE account_move SET l10n_es_edi_verifactu_refund_reason = 'R3' WHERE id = %s",
    (refund.id,),
)
env.cr.execute(
    "UPDATE account_move SET l10n_es_edi_verifactu_clave_regimen = '02' WHERE id = %s",
    (export.id,),
)
# the document chain of the company and a document of the export
sequence = env["ir.sequence"].create(
    {"name": "OU20 Veri*Factu chain", "implementation": "no_gap"}
)
env.cr.execute(
    """
    UPDATE res_company
    SET l10n_es_edi_verifactu_chain_sequence_id = %s,
        l10n_es_edi_verifactu_next_batch_time = '2026-11-02 10:00:00'
    WHERE id = %s
    """,
    (sequence.id, company.id),
)
env.cr.execute(
    """
    INSERT INTO l10n_es_edi_verifactu_document (
        company_id, move_id, chain_index, document_type, state, create_date
    )
    VALUES (%s, %s, 1, 'submission', 'accepted', now())
    """,
    (company.id, export.id),
)
env.cr.commit()
