env = locals().get("env")
down_payment = env["product.product"].create(
    {"name": "OU20 pos_sale down payment", "type": "service"}
)
for code, name, product in (
    ("OUSA1", "OU20 pos_sale own", down_payment),
    ("OUSA2", "OU20 pos_sale empty", env["product.product"]),
):
    journal, payment_method_ids = env["pos.config"]._create_journal_and_payment_methods(
        cash_journal_vals={"name": f"{name} cash", "code": code}
    )
    env["pos.config"].create(
        {
            "name": name,
            "journal_id": journal.id,
            "payment_method_ids": [(6, 0, payment_method_ids)],
            "down_payment_product_id": product.id,
        }
    )
env.cr.commit()
