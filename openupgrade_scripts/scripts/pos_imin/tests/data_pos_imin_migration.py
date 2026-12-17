env = locals().get("env")
for number, (name, other_devices, cashdrawer) in enumerate(
    (("drawer", True, True), ("printer", True, False), ("none", False, False)),
    start=1,
):
    journal, payment_method_ids = env["pos.config"]._create_journal_and_payment_methods(
        cash_journal_vals={
            "name": f"OU20 pos_imin cash {number}",
            "code": f"OU2I{number}",
        }
    )
    env["pos.config"].create(
        {
            "name": f"OU20 pos_imin {name}",
            "journal_id": journal.id,
            "payment_method_ids": [(6, 0, payment_method_ids)],
            "other_devices": other_devices,
            "iface_cashdrawer": cashdrawer,
        }
    )
env.cr.commit()
