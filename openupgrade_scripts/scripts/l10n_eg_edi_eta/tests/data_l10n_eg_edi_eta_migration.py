import base64
import json

env = locals().get("env")
# own company, so the data does not depend on the demo data
company = env["res.company"].search([("name", "=", "OU20 EG company")])
if not company:
    company = env["res.company"].create(
        {"name": "OU20 EG company", "country_id": env.ref("base.eg").id}
    )
    env["account.chart.template"].try_loading("eg", company, install_demo=False)
company.write({"l10n_eg_production_env": True, "l10n_eg_invoicing_threshold": 50000})
product = env["product.product"].create(
    {"name": "OU20 EG product", "l10n_eg_eta_code": "EG-OU20-1"}
)
partner = env["res.partner"].create(
    {"name": "OU20 EG partner", "country_id": env.ref("base.eg").id}
)
move = (
    env["account.move"]
    .with_company(company)
    .create(
        {
            "move_type": "out_invoice",
            "partner_id": partner.id,
            "invoice_line_ids": [
                (0, 0, {"product_id": product.id, "quantity": 1, "price_unit": 100})
            ],
        }
    )
)
# the answer of the ETA, as v19 kept it on the invoice
move.l10n_eg_eta_json_doc_file = base64.b64encode(
    json.dumps(
        {
            "request": {},
            "response": {
                "l10n_eg_uuid": "OU20UUID",
                "l10n_eg_long_id": "OU20LONGID",
                "l10n_eg_submission_number": "OU20SUBMISSION",
            },
        }
    ).encode()
)
env.cr.execute(
    """
    UPDATE account_move
    SET l10n_eg_uuid = 'OU20UUID', l10n_eg_submission_number = 'OU20SUBMISSION'
    WHERE id = %s
    """,
    (move.id,),
)
env.cr.execute(
    "INSERT INTO account_edi_document (move_id, edi_format_id, state) "
    "VALUES (%s, %s, 'sent')",
    (move.id, env.ref("l10n_eg_edi_eta.edi_eg_eta").id),
)
# a second invoice that ETA found invalid
invalid = move.copy()
env.cr.execute(
    "UPDATE account_move SET l10n_eg_uuid = 'OU20UUID2' WHERE id = %s", (invalid.id,)
)
env.cr.execute(
    "INSERT INTO account_edi_document "
    "(move_id, edi_format_id, state, blocking_level, error) "
    "VALUES (%s, %s, 'to_send', 'error', 'OU20 invalid')",
    (invalid.id, env.ref("l10n_eg_edi_eta.edi_eg_eta").id),
)
env["ir.config_parameter"].set_param("ou20.l10n_eg_edi_eta.move", str(move.id))
env["ir.config_parameter"].set_param("ou20.l10n_eg_edi_eta.invalid", str(invalid.id))
env.cr.commit()
