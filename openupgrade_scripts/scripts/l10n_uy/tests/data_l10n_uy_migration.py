env = locals().get("env")
# partners with v19 identification types, the number is in vat. The
# number is written in SQL to skip the v19 format checks.
country = env.ref("base.uy")
partners = [
    ("OU20 UY CI", "l10n_uy.it_ci", "12345672"),
    ("OU20 UY other", "l10n_uy.it_other", "A-1"),
    ("OU20 UY RUT", "l10n_uy.it_rut", "215521750017"),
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
env.cr.commit()
