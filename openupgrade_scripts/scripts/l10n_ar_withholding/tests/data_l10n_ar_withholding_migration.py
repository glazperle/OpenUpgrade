from odoo import Command

env = locals().get("env")
company = env["res.company"].search([("name", "=", "OU20 AR company")], limit=1)
if not company:
    company = env["res.company"].create(
        {"name": "OU20 AR company", "country_id": env.ref("base.ar").id}
    )
    env["account.chart.template"].try_loading("ar_ri", company, install_demo=False)
sequence = env["ir.sequence"].create(
    {"name": "OU20 AR withholding", "company_id": company.id}
)
group = env["account.tax.group"].search([("company_id", "=", company.id)], limit=1)
env["account.tax"].create(
    [
        {
            "name": f"OU20 AR {payment_type}",
            "type_tax_use": "none",
            "amount": 2,
            "company_id": company.id,
            "country_id": env.ref("base.ar").id,
            "tax_group_id": group.id,
            "l10n_ar_withholding_payment_type": payment_type,
            "l10n_ar_tax_type": "earnings",
            "l10n_ar_withholding_sequence_id": sequence.id,
        }
        for payment_type in ("supplier", "customer")
    ]
)
env.cr.commit()

# a vendor payment that withheld a tax, registered like v19 does

company.partner_id.write(
    {
        "l10n_ar_afip_responsibility_type_id": env.ref("l10n_ar.res_IVARI").id,
        "l10n_latam_identification_type_id": env.ref("l10n_ar.it_cuit").id,
        "vat": "30111111118",
        "country_id": env.ref("base.ar").id,
    }
)
company.l10n_ar_afip_start_date = "2026-01-01"
company_env = env(context=dict(env.context, allowed_company_ids=[company.id]))
vendor = company_env["res.partner"].create(
    {
        "name": "OU20 AR vendor",
        "is_company": True,
        "country_id": env.ref("base.ar").id,
        "l10n_latam_identification_type_id": env.ref("l10n_ar.it_cuit").id,
        "vat": "30714295698",
        "l10n_ar_afip_responsibility_type_id": env.ref("l10n_ar.res_IVARI").id,
    }
)
vat_21 = company_env.ref(f"account.{company.id}_ri_tax_vat_21_compras")
withholding_tax = company_env.ref(
    f"account.{company.id}_ex_tax_withholding_iibb_caba_applied"
)
withholding_tax.write(
    {
        "amount": 10,
        "amount_type": "percent",
        "l10n_ar_withholding_sequence_id": company_env["ir.sequence"]
        .create({"name": "OU20 AR payment withholding", "padding": 4})
        .id,
    }
)
usd = env.ref("base.USD")
usd.active = True
company_env["res.currency.rate"].create(
    {
        "name": "2026-01-01",
        "rate": 0.001,
        "currency_id": usd.id,
        "company_id": company.id,
    }
)


def withholding_payment(number, currency=None):
    """Pay a vendor bill of 1000 + VAT with a withholding of 10% on 1000"""
    bill = company_env["account.move"].create(
        {
            "move_type": "in_invoice",
            "partner_id": vendor.id,
            "invoice_date": "2026-01-01",
            "date": "2026-01-01",
            "currency_id": (currency or company.currency_id).id,
            "l10n_latam_document_number": number,
            "invoice_line_ids": [
                Command.create(
                    {
                        "name": "OU20 service",
                        "price_unit": 1000.0,
                        "tax_ids": [Command.set(vat_21.ids)],
                    }
                )
            ],
        }
    )
    bill.action_post()
    wizard = (
        company_env["account.payment.register"]
        .with_context(active_model="account.move", active_ids=bill.ids)
        .create({"payment_date": "2026-01-01"})
    )
    wizard.l10n_ar_withholding_ids = [
        Command.clear(),
        Command.create(
            {"tax_id": withholding_tax.id, "base_amount": 1000.0, "amount": 0}
        ),
    ]
    wizard.l10n_ar_withholding_ids._compute_amount()
    return company_env["account.payment"].browse(
        wizard.action_create_payments()["res_id"]
    )


posted = withholding_payment("0001-00000001")
foreign = withholding_payment("0001-00000002", usd)
draft = withholding_payment("0001-00000003")
draft.action_draft()
env["ir.config_parameter"].set_param(
    "ou20.l10n_ar_withholding.payments",
    ",".join(
        f"{payment.id}:{len(payment.move_id.line_ids)}"
        for payment in (posted, foreign, draft)
    ),
)
env.cr.commit()
