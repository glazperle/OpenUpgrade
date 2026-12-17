env = locals().get("env")
# a Mexican bank with its ABM code; one account with a CLABE besides its
# account number, one with a CLABE that is no valid CLABE, one with 18 digits
# that fail the checksum of a CLABE
bank = env["res.bank"].create({"name": "OU20 MX bank", "l10n_mx_edi_code": "072"})
partner = env["res.partner"].create(
    {"name": "OU20 MX partner", "country_id": env.ref("base.mx").id}
)
for number, clabe in (
    ("OU20MX0001", "072580010990000001"),
    ("OU20MX0002", "1234"),
    ("OU20MX0003", "072580010990000002"),
):
    env["res.partner.bank"].create(
        {
            "acc_number": number,
            "partner_id": partner.id,
            "bank_id": bank.id,
            "l10n_mx_edi_clabe": clabe,
        }
    )
env.cr.commit()
