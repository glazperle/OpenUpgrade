env = locals().get("env")
# a partner with a tax office of v19 (l10n_tr_nilvera_einvoice_extended)
tax_office = env.ref(
    "l10n_tr_nilvera_einvoice_extended.l10n_tr_nilvera_einvoice_extended_tax_office_001"
)
env["res.partner"].create(
    {
        "name": "OU20 TR partner",
        "country_id": env.ref("base.tr").id,
        "l10n_tr_tax_office_id": tax_office.id,
    }
)
env.cr.commit()
