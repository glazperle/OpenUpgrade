from odoo import Command, fields

env = locals().get("env")
company = env["res.company"].search([("name", "=", "OU20 AR company")], limit=1)
if not company:
    company = env["res.company"].create(
        {"name": "OU20 AR company", "country_id": env.ref("base.ar").id}
    )
    env["account.chart.template"].try_loading("ar_ri", company, install_demo=False)
journal = env["account.journal"].search(
    [
        ("company_id", "=", company.id),
        ("inbound_payment_method_line_ids.code", "=", "new_third_party_checks"),
    ],
    limit=1,
)
partner = env["res.partner"].create({"name": "OU20 check customer"})
bank = env["res.bank"].create({"name": "OU20 check bank"})
other_bank = env["res.bank"].create({"name": "OU20 other bank"})
env["res.partner.bank"].create(
    [
        {"acc_number": "OU20CHK1", "partner_id": partner.id, "bank_id": other_bank.id},
        {"acc_number": "OU20CHK2", "partner_id": partner.id, "bank_id": bank.id},
    ]
)
payment = (
    env["account.payment"]
    .with_company(company)
    .create(
        {
            "partner_id": partner.id,
            "payment_type": "inbound",
            "partner_type": "customer",
            "journal_id": journal.id,
            "payment_method_line_id": journal._get_available_payment_method_lines(
                "inbound"
            )
            .filtered(lambda line: line.code == "new_third_party_checks")
            .id,
            "l10n_latam_new_check_ids": [
                Command.create(
                    {
                        "name": "00000001",
                        "amount": 1,
                        "payment_date": fields.Date.today(),
                    }
                ),
                Command.create(
                    {
                        "name": "00000002",
                        "amount": 1,
                        "payment_date": fields.Date.today(),
                    }
                ),
            ],
        }
    )
)
checks = payment.l10n_latam_new_check_ids.sorted("name")
# the first check is drawn on the bank of the second account, the second one has
# no bank
checks[0].bank_id = bank
env.flush_all()
env.cr.execute(
    "UPDATE l10n_latam_check SET bank_id = NULL WHERE id = %s", (checks[1].id,)
)
env.cr.commit()
