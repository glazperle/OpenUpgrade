env = locals().get("env")
method = env["pos.config"]._create_cash_payment_method(
    {"name": "OU20 pos_cashdro cash", "code": "OU20D"}
)
method.write({"name": "OU20 pos_cashdro", "payment_method_type": "cashdro"})
env.cr.commit()
