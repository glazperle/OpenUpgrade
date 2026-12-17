env = locals().get("env")
env["pos.payment.method"].create(
    [
        # archived: the data of other modules creates point of sale configurations
        # with the payment methods without journal of the company
        {
            "name": "OU20 pos_online_payment online",
            "is_online_payment": True,
            "active": False,
        },
        {"name": "OU20 pos_online_payment customer account"},
    ]
)
env.cr.commit()
