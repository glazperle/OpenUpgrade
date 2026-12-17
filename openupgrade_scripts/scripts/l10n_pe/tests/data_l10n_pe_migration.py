env = locals().get("env")
# partners with v19 identification types, the number is in vat. The
# number is written in SQL to skip the v19 format checks.
country = env.ref("base.pe")
partners = [
    ("OU20 PE DNI", "l10n_pe.it_DNI", "40000004"),
    ("OU20 PE passport", "l10n_latam_base.it_pass", "P7654321"),
    ("OU20 PE RUC", "l10n_pe.it_RUC", "20557912879"),
]
for name, identification_type, number in partners:
    partner = env["res.partner"].create(
        {
            "name": name,
            "country_id": country.id,
            "l10n_latam_identification_type_id": env.ref(identification_type).id,
        }
    )
    env.cr.execute("UPDATE res_partner SET vat=%s WHERE id=%s", (number, partner.id))
bank = env["res.bank"].create({"name": "OU20 PE bank", "l10n_pe_edi_code": "002"})
env["res.partner.bank"].create(
    {
        "acc_number": "OU20PE0001",
        "partner_id": env["res.partner"].search([("name", "=", "OU20 PE RUC")]).id,
        "bank_id": bank.id,
    }
)
env.cr.commit()
