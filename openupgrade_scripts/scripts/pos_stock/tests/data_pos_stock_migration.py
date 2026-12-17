env = locals().get("env")
journal, payment_method_ids = env["pos.config"]._create_journal_and_payment_methods(
    cash_journal_vals={"name": "OU20 pos_stock cash", "code": "OU20S"}
)
config = env["pos.config"].create(
    {
        "name": "OU20 pos_stock",
        "journal_id": journal.id,
        "payment_method_ids": [(6, 0, payment_method_ids)],
        "ship_later": True,
    }
)
session = env["pos.session"].create({"config_id": config.id, "user_id": env.uid})
product = env["product.product"].create(
    {
        "name": "OU20 pos_stock product",
        "is_storable": True,
        "tracking": "lot",
        "available_in_pos": True,
        "list_price": 10.0,
    }
)
env["pos.order"].create(
    {
        "name": "OU20 pos_stock order",
        "session_id": session.id,
        "company_id": config.company_id.id,
        "amount_tax": 0.0,
        "amount_total": 10.0,
        "amount_paid": 0.0,
        "amount_return": 0.0,
        "lines": [
            (
                0,
                0,
                {
                    "product_id": product.id,
                    "qty": 1.0,
                    "price_unit": 10.0,
                    "price_subtotal": 10.0,
                    "price_subtotal_incl": 10.0,
                    "pack_lot_ids": [(0, 0, {"lot_name": "OU20-LOT-1"})],
                },
            )
        ],
    }
)
env.cr.commit()
