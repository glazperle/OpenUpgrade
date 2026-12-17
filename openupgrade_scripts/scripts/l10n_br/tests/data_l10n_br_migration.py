env = locals().get("env")
# partners with v19 identification types, the number is in vat. The
# number is written in SQL to skip the v19 format checks.
country = env.ref("base.br")
partners = [
    ("OU20 BR CPF", "l10n_br.cpf", "52998224725"),
    ("OU20 BR CNPJ", "l10n_br.cnpj", "16727230000197"),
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
