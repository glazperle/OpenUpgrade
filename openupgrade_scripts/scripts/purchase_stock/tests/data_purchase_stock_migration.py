env = locals().get("env")
company = env.ref("base.main_company")
warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
unit = env.ref("uom.product_uom_unit")

vendor = env["res.partner"].create({"name": "OU20 punctual vendor"})
product = env["product.product"].create(
    {
        "name": "OU20 stocked washer",
        "type": "consu",
        "is_storable": True,
        "uom_id": unit.id,
    }
)


def order(reference, confirm=False, cancel=False):
    po = env["purchase.order"].create(
        {
            "partner_id": vendor.id,
            "partner_ref": reference,
            "company_id": company.id,
            "order_line": [
                (
                    0,
                    0,
                    {
                        "display_type": "line_note",
                        "name": "OU20 note",
                        "product_qty": 0,
                    },
                ),
                (
                    0,
                    0,
                    {
                        "product_id": product.id,
                        "product_qty": 4,
                        "price_unit": 3,
                        "date_planned": "2026-04-10 08:00:00",
                    },
                ),
                (
                    0,
                    0,
                    {
                        "product_id": product.id,
                        "product_qty": 6,
                        "price_unit": 3,
                        "date_planned": "2026-04-07 08:00:00",
                    },
                ),
            ],
        }
    )
    if confirm:
        po.button_confirm()
    if cancel:
        po.button_cancel()
    return po


confirmed = order("OU20 stock confirmed", confirm=True)
order("OU20 stock draft")
order("OU20 stock cancelled after confirmation", confirm=True, cancel=True)
order("OU20 stock cancelled draft", cancel=True)

# the final location of a line (renamed to forecasted_location_id)
customers = env.ref("stock.stock_location_customers")
env.cr.execute(
    """
    UPDATE purchase_order_line SET location_final_id = %s
    WHERE order_id = %s AND display_type IS NULL
    """,
    (customers.id, confirmed.id),
)
company.days_to_purchase = 2.6
env.cr.commit()
