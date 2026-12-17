env = locals().get("env")
env["pos.payment.method"].create(
    [
        {
            "name": "OU20 pos_safaricom",
            "payment_method_type": "terminal",
            "use_payment_terminal": "safaricom",
            "business_short_code": "174379-600000",
            "safaricom_test_mode": False,
        },
        {
            "name": "OU20 pos_safaricom test mode",
            "payment_method_type": "terminal",
            "use_payment_terminal": "safaricom",
            "business_short_code": "174379-600001",
            "safaricom_test_mode": True,
        },
    ]
)
env.cr.commit()
