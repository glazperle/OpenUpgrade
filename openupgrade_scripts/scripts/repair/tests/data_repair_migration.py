env = locals().get("env")
# without demo data (the OCA test database has none)
customer = env["res.partner"].create({"name": "OU20 repair customer"})
device = env["product.product"].create(
    {"name": "OU20 repaired device", "type": "consu"}
)

# a repair in progress, in dozens
repair = env["repair.order"].create(
    {
        "name": "OU20 under repair",
        "product_id": device.id,
        "product_uom": env.ref("uom.product_uom_dozen").id,
        "partner_id": customer.id,
    }
)
repair.action_repair_start()

# sale orders with two repairs each
service = env["product.product"].create(
    {
        "name": "OU20 repair service",
        "type": "service",
        "service_tracking": "repair",
        "list_price": 30.75,
    }
)


def repair_order(reference):
    order = env["sale.order"].create(
        {
            "partner_id": customer.id,
            "client_order_ref": reference,
            "order_line": [
                (0, 0, {"product_id": service.id, "product_uom_qty": 1}),
                (0, 0, {"product_id": service.id, "product_uom_qty": 1}),
            ],
        }
    )
    order.action_confirm()
    return order


# both repairs invoiced at once
repair_order("OU20 repair order")._create_invoices()
# the first repair is cancelled (its line set to 0), only the second is invoiced
order = repair_order("OU20 repair order, first cancelled")
order.order_line[0].product_uom_qty = 0
order._create_invoices()
env.cr.commit()
