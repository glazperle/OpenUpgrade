env = locals().get("env")
# partners with v19 identification types, the number is in vat. The
# number is written in SQL to skip the v19 format checks.
country = env.ref("base.co")
partners = [
    ("OU20 CO citizen id", "l10n_co.national_citizen_id", "1020304050"),
    ("OU20 CO PPT", "l10n_co.48", "998877"),
    ("OU20 CO NIT", "l10n_co.rut", "900373115"),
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
