env = locals().get("env")
vals = {
    "name": "OU20 pos_adyen",
    "payment_method_type": "terminal",
    "use_payment_terminal": "adyen",
    "adyen_terminal_identifier": "P400Plus-OU20000001",
}
# field of pos_restaurant_adyen in v19, merged into pos_adyen
if "adyen_merchant_account" in env["pos.payment.method"]._fields:
    vals["adyen_merchant_account"] = "OU20MerchantPOS"
env["pos.payment.method"].create(vals)
env.cr.commit()
