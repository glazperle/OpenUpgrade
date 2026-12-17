env = locals().get("env")
method = env["pos.config"]._create_cash_payment_method(
    {"name": "OU20 pos_glory_cash cash", "code": "OU20G"}
)
method.write({"name": "OU20 pos_glory_cash", "payment_method_type": "glory_cash"})
env.cr.commit()
