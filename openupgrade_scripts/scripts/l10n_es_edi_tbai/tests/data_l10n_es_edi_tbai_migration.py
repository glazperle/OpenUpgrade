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


# a refund with a TicketBAI refund reason
refund = invoice("OU20 ES TicketBAI refund", "out_refund")
env.cr.execute(
    "UPDATE account_move SET l10n_es_tbai_refund_reason = 'R2' WHERE id = %s",
    (refund.id,),
)
env.cr.commit()
