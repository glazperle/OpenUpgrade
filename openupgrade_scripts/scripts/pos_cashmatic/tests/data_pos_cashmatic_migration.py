env = locals().get("env")
method = env["pos.config"]._create_cash_payment_method(
    {"name": "OU20 pos_cashmatic cash", "code": "OU20M"}
)
method.write({"name": "OU20 pos_cashmatic", "payment_method_type": "cashmatic"})
env.cr.commit()
