env = locals().get("env")
company = env.company
env["account.tax"].create(
    {
        "name": "OU20 withholding",
        "amount": -10,
        "type_tax_use": "purchase",
        "is_withholding_tax_on_payment": True,
        "company_id": company.id,
    }
)
journal = env["account.journal"].search(
    [("company_id", "=", company.id), ("type", "=", "bank")], limit=1
)
partner = env["res.partner"].create({"name": "OU20 withholding vendor"})
payments = env["account.payment"].create(
    [
        {
            "memo": memo,
            "payment_type": "outbound",
            "partner_type": "supplier",
            "partner_id": partner.id,
            "amount": 100,
            "journal_id": journal.id,
        }
        for memo in ("OU20 withheld", "OU20 not withheld")
    ]
)
# the flag follows the withholding lines in v19, set it directly
env.flush_all()
env.cr.execute(
    "UPDATE account_payment SET should_withhold_tax = (memo = 'OU20 withheld') "
    "WHERE id IN %s",
    (tuple(payments.ids),),
)
env.cr.commit()
