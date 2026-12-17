env = locals().get("env")
# a customer branch with its TKU and a NIK, using the NIK as buyer document
env["res.partner"].create(
    {
        "name": "OU20 ID partner",
        "country_id": env.ref("base.id").id,
        "l10n_id_tku": "000001",
        "l10n_id_nik": "3171234567890123",
        "l10n_id_buyer_document_type": "NIK",
    }
)
env.cr.commit()
