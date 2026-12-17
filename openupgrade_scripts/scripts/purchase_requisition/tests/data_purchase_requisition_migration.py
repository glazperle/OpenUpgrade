env = locals().get("env")

vendor_a = env["res.partner"].create({"name": "OU20 tender vendor A"})
vendor_b = env["res.partner"].create({"name": "OU20 tender vendor B"})
product = env["product.product"].create(
    {"name": "OU20 tender product", "type": "consu", "purchase_ok": True}
)

# an RFQ with an alternative RFQ
rfq_a = env["purchase.order"].create(
    {
        "partner_id": vendor_a.id,
        "partner_ref": "OU20 alternative A",
        "order_line": [
            (0, 0, {"product_id": product.id, "product_qty": 3, "price_unit": 10})
        ],
    }
)
rfq_b = env["purchase.order"].create(
    {
        "partner_id": vendor_b.id,
        "partner_ref": "OU20 alternative B",
        "order_line": [
            (0, 0, {"product_id": product.id, "product_qty": 3, "price_unit": 9})
        ],
    }
)
env["purchase.order.group"].create({"order_ids": [(6, 0, [rfq_a.id, rfq_b.id])]})

# an agreement with a line in another unit than the product's
env["purchase.requisition"].create(
    {
        "vendor_id": vendor_a.id,
        "requisition_type": "blanket_order",
        "reference": "OU20 agreement",
        "line_ids": [
            (
                0,
                0,
                {
                    "product_id": product.id,
                    "product_qty": 2,
                    "product_uom_id": env.ref("uom.product_uom_dozen").id,
                    "price_unit": 15.555,
                },
            ),
            (
                0,
                0,
                {
                    "product_id": product.id,
                    "product_qty": 3,
                    "price_unit": 0.3333,
                },
            ),
            # a tie: half a cent rounds up, as the currency rounding does
            (
                0,
                0,
                {
                    "product_id": product.id,
                    "product_qty": 1,
                    "price_unit": 1.005,
                },
            ),
        ],
    }
)
env.cr.commit()
