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


# a simplified invoice, and one that v19 did not mark simplified although the
# partner has no tax id
simplified = invoice("OU20 ES simplified")
regular = invoice("OU20 ES regular")
env.cr.execute(
    "UPDATE account_move SET l10n_es_is_simplified = (id = %s) WHERE id IN %s",
    (simplified.id, (simplified.id, regular.id)),
)
# a special VAT regime of Veri*Factu
if "l10n_es_edi_verifactu_special_vat_regime" in company._fields:
    company.l10n_es_edi_verifactu_special_vat_regime = "recargo"
# a tax without applicability, as in a database without Veri*Factu
if "l10n_es_applicability" in env["account.tax"]._fields:
    env.cr.execute(
        """
        UPDATE account_tax SET l10n_es_applicability = NULL WHERE id = (
            SELECT res_id FROM ir_model_data
            WHERE module = 'account' AND name = %s
        )
        """,
        (f"{company.id}_account_tax_template_s_iva21b",),
    )
# an import declaration that uses the DUA valuation product of 21 %
bill = (
    env["account.move"]
    .with_company(company)
    .create(
        {
            "move_type": "in_invoice",
            "partner_id": partner.id,
            "ref": "OU20 ES DUA",
            "invoice_date": "2026-11-02",
            "invoice_line_ids": [
                (
                    0,
                    0,
                    {
                        "product_id": env.ref("l10n_es.product_dua_valuation_21").id,
                        "quantity": 1,
                        "price_unit": 50,
                    },
                )
            ],
        }
    )
)
# a company on a chart of the Canary Islands
canary = env["res.company"].create(
    {
        "name": "OU20 ES canary company",
        "country_id": env.ref("base.es").id,
        "state_id": env.ref("base.state_es_gc").id,
    }
)
env["account.chart.template"].try_loading("es_canary_pymes", canary, install_demo=False)
env.cr.commit()
