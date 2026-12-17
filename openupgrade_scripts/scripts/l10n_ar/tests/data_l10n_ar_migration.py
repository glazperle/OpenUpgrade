env = locals().get("env")
# partners with each kind of v19 identification type, the number is in vat
argentina = env.ref("base.ar")
partners = [
    ("OU20 AR DNI", "l10n_ar.it_dni", "20123456", "base.state_ar_b"),
    ("OU20 AR CI", "l10n_ar.it_CCor", "1234567", "base.state_ar_x"),
    ("OU20 AR passport", "l10n_latam_base.it_pass", "AB123456", False),
    ("OU20 AR foreign id", "l10n_latam_base.it_fid", "X9876", False),
    ("OU20 AR CUIT", "l10n_ar.it_cuit", "20222222223", False),
]
for name, identification_type, number, state in partners:
    partner = env["res.partner"].create(
        {
            "name": name,
            "country_id": argentina.id,
            "state_id": state and env.ref(state).id,
            "l10n_latam_identification_type_id": env.ref(identification_type).id,
            "vat": number,
        }
    )
# a contact shares the identification of its company
env["res.partner"].create(
    {
        "name": "OU20 AR DNI contact",
        "parent_id": env["res.partner"].search([("name", "=", "OU20 AR DNI")]).id,
    }
)
# an empty company registry becomes an empty OTHER identifier in base
env.cr.execute(
    "UPDATE res_partner SET company_registry='' WHERE name='OU20 AR foreign id'"
)
env.cr.commit()
