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
# an order of an own point of sale with a refund reason
config = env["pos.config"].search([("name", "=", "OU20 ES point of sale")], limit=1)
if not config:
    config = (
        env["pos.config"]
        .with_company(company)
        .create({"name": "OU20 ES point of sale"})
    )
session = env["pos.session"].search([("config_id", "=", config.id)], limit=1)
if not session:
    session = (
        env["pos.session"]
        .with_company(company)
        .create({"config_id": config.id, "user_id": env.uid})
    )
order = (
    env["pos.order"]
    .with_company(company)
    .create(
        {
            "session_id": session.id,
            "company_id": company.id,
            "amount_tax": 0,
            "amount_total": 0,
            "amount_paid": 0,
            "amount_return": 0,
        }
    )
)
env.cr.execute(
    "UPDATE pos_order SET l10n_es_edi_verifactu_refund_reason = %s WHERE id = %s",
    ("R5", order.id),
)
order_id = order.id
env["ir.config_parameter"].set_param(
    "ou20.l10n_es_edi_verifactu_pos.order", str(order_id)
)
env.cr.commit()
