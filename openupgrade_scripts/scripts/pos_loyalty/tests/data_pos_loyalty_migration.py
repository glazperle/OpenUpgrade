env = locals().get("env")
journal, payment_method_ids = env["pos.config"]._create_journal_and_payment_methods(
    cash_journal_vals={"name": "OU20 pos_loyalty cash", "code": "OULOY"}
)
config = env["pos.config"].create(
    {
        "name": "OU20 pos_loyalty",
        "journal_id": journal.id,
        "payment_method_ids": [(6, 0, payment_method_ids)],
    }
)
session = env["pos.session"].create({"config_id": config.id, "user_id": env.uid})
product = env["product.product"].create(
    {"name": "OU20 pos_loyalty product", "available_in_pos": True, "list_price": 10.0}
)
program = env["loyalty.program"].create(
    {
        "name": "OU20 pos_loyalty program",
        "program_type": "coupons",
        "pos_ok": True,
        "reward_ids": [
            (
                0,
                0,
                {
                    "reward_type": "discount",
                    "discount": 10.0,
                    "discount_mode": "percent",
                    "required_points": 1.0,
                },
            )
        ],
    }
)
card = env["loyalty.card"].create(
    {"program_id": program.id, "points": 2.0, "code": "OU20-COUPON-1"}
)
env["pos.order"].create(
    {
        "name": "OU20 pos_loyalty order",
        "session_id": session.id,
        "company_id": config.company_id.id,
        "amount_tax": 0.0,
        "amount_total": 9.0,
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
                },
            ),
            (
                0,
                0,
                {
                    "product_id": program.reward_ids.discount_line_product_id.id,
                    "qty": 1.0,
                    "price_unit": -1.0,
                    "price_subtotal": -1.0,
                    "price_subtotal_incl": -1.0,
                    "is_reward_line": True,
                    "reward_id": program.reward_ids.id,
                    "coupon_id": card.id,
                    "reward_identifier_code": "ou20",
                    "points_cost": 1.0,
                },
            ),
        ],
    }
)
gift_card_product = env["product.product"].create(
    {
        "name": "OU20 pos_loyalty gift card",
        "type": "service",
        "available_in_pos": True,
        "list_price": 50.0,
    }
)
gift_card_program = env["loyalty.program"].create(
    {
        "name": "OU20 pos_loyalty gift cards",
        "program_type": "gift_card",
        "applies_on": "future",
        "trigger": "auto",
        "pos_ok": True,
        "rule_ids": [
            (
                0,
                0,
                {
                    "reward_point_amount": 1.0,
                    "reward_point_mode": "money",
                    "reward_point_split": True,
                    "product_ids": [(6, 0, gift_card_product.ids)],
                },
            )
        ],
        "reward_ids": [
            (
                0,
                0,
                {
                    "reward_type": "discount",
                    "discount_mode": "per_point",
                    "discount": 1.0,
                    "discount_applicability": "order",
                    "required_points": 1.0,
                },
            )
        ],
    }
)
gift_card_order = env["pos.order"].create(
    {
        "name": "OU20 pos_loyalty gift card order",
        "session_id": session.id,
        "company_id": config.company_id.id,
        "amount_tax": 0.0,
        "amount_total": 50.0,
        "amount_paid": 0.0,
        "amount_return": 0.0,
        "lines": [
            (
                0,
                0,
                {
                    "product_id": gift_card_product.id,
                    "qty": 1.0,
                    "price_unit": 50.0,
                    "price_subtotal": 50.0,
                    "price_subtotal_incl": 50.0,
                },
            ),
            (
                0,
                0,
                {
                    "product_id": product.id,
                    "qty": 1.0,
                    "price_unit": 10.0,
                    "price_subtotal": 10.0,
                    "price_subtotal_incl": 10.0,
                },
            ),
        ],
    }
)
gift_card = env["loyalty.card"].create(
    {
        "program_id": gift_card_program.id,
        "points": 50.0,
        "code": "OU20-GIFT-1",
        "source_pos_order_id": gift_card_order.id,
    }
)
env["loyalty.history"].create(
    {
        "card_id": gift_card.id,
        "order_model": "pos.order",
        "order_id": gift_card_order.id,
        "description": "OU20 pos_loyalty gift card",
        "issued": 50.0,
        "used": 0.0,
    }
)
env.cr.commit()
