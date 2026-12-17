env = locals().get("env")
intermediary = env["res.bank"].create({"name": "OU20 intermediary", "bic": "OUIBUS33"})
bank = env["res.bank"].create(
    {"name": "OU20 US bank", "intermediary_bank_id": intermediary.id}
)
env["res.partner.bank"].create(
    {
        "acc_number": "OU20US0001",
        "partner_id": env.ref("base.main_partner").id,
        "bank_id": bank.id,
    }
)
env.cr.commit()
