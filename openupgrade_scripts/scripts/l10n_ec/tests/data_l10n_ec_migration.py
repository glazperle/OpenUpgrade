env = locals().get("env")
# partners with v19 identification types, the number is in vat. The
# number is written in SQL to skip the v19 format checks.
country = env.ref("base.ec")
partners = [
    ("OU20 EC citizenship", "l10n_ec.ec_dni", "1710034065"),
    ("OU20 EC passport", "l10n_ec.ec_passport", "P123456"),
    ("OU20 EC RUC", "l10n_ec.ec_ruc", "1792146739001"),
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
