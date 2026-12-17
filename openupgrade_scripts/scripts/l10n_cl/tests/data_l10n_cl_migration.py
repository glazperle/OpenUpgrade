env = locals().get("env")
# partners with v19 identification types, the number is in vat. The
# number is written in SQL to skip the v19 format checks.
country = env.ref("base.cl")
partners = [
    ("OU20 CL RUN", "l10n_cl.it_RUN", "11111111-1"),
    ("OU20 CL foreign id card", "l10n_cl.it_DNI", "X123456"),
    ("OU20 CL RUT", "l10n_cl.it_RUT", "76086428-5"),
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
bank = env["res.bank"].create({"name": "OU20 CL bank", "l10n_cl_sbif_code": "012"})
env["res.partner.bank"].create(
    {
        "acc_number": "OU20CL0001",
        "partner_id": env["res.partner"].search([("name", "=", "OU20 CL RUT")]).id,
        "bank_id": bank.id,
    }
)
env.cr.commit()
