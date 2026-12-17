env = locals().get("env")
if not env["stock.lot"].search([("name", "=like", "OU20-DROPSHIP-%")]):
    Partner = env["res.partner"]
    vendor = Partner.create({"name": "OU20 dropship vendor"})
    customer = Partner.create({"name": "OU20 dropship customer", "is_company": True})
    product = env["product.product"].create(
        {
            "name": "OU20 dropship lot product",
            "is_storable": True,
            "tracking": "lot",
            "seller_ids": [(0, 0, {"partner_id": vendor.id})],
            "route_ids": [(4, env.ref("stock_dropshipping.route_drop_shipping").id)],
        }
    )

    def dropship(shipping, lot_name):
        """Sell, buy and validate the dropship of one unit with the lot lot_name"""
        order = env["sale.order"].create(
            {
                "partner_id": customer.id,
                "partner_shipping_id": shipping.id,
                "order_line": [(0, 0, {"product_id": product.id})],
            }
        )
        order.action_confirm()
        purchase = env["purchase.order"].search(
            [("partner_id", "=", vendor.id), ("state", "=", "draft")]
        )
        purchase.button_confirm()
        picking = purchase.picking_ids
        picking.move_line_ids.lot_name = lot_name
        picking.move_ids.picked = True
        picking.button_validate()
        return purchase

    # the dropship address of the purchase order comes first, then the
    # delivery address of the sale order
    first = dropship(
        Partner.create(
            {
                "name": "OU20 dropship delivery 1",
                "type": "delivery",
                "parent_id": customer.id,
            }
        ),
        "OU20-DROPSHIP-1",
    )
    purchase_address = Partner.create(
        {"name": "OU20 dropship purchase address", "parent_id": customer.id}
    )
    second = dropship(
        Partner.create(
            {
                "name": "OU20 dropship delivery 2",
                "type": "delivery",
                "parent_id": customer.id,
            }
        ),
        "OU20-DROPSHIP-2",
    )
    # a dropship with the outgoing operation type: v20 gives its lot the delivery
    # address of the sale order, not the partner of the transfer (stock leaves
    # it to stock_dropshipping)
    warehouse = env["stock.warehouse"].search(
        [("company_id", "=", env.company.id)], limit=1
    )
    supplier_location = env.ref("stock.stock_location_suppliers")
    customer_location = env.ref("stock.stock_location_customers")
    outgoing_order = env["sale.order"].create(
        {
            "partner_id": customer.id,
            "partner_shipping_id": Partner.create(
                {
                    "name": "OU20 dropship delivery 3",
                    "type": "delivery",
                    "parent_id": customer.id,
                }
            ).id,
        }
    )
    outgoing = env["stock.picking"].create(
        {
            "picking_type_id": warehouse.out_type_id.id,
            "location_id": supplier_location.id,
            "location_dest_id": customer_location.id,
            "partner_id": Partner.create({"name": "OU20 dropship transfer partner"}).id,
            "move_ids": [
                (
                    0,
                    0,
                    {
                        "product_id": product.id,
                        "product_uom_qty": 1,
                        "location_id": supplier_location.id,
                        "location_dest_id": customer_location.id,
                    },
                )
            ],
        }
    )
    outgoing.action_confirm()
    outgoing.action_assign()
    # the outgoing operation type takes existing lots only
    outgoing.move_line_ids.lot_id = env["stock.lot"].create(
        {"name": "OU20-DROPSHIP-3", "product_id": product.id}
    )
    outgoing.move_ids.picked = True
    outgoing.button_validate()
    env.flush_all()
    env.cr.execute(
        "UPDATE stock_picking SET sale_id = %s WHERE id = %s",
        (outgoing_order.id, outgoing.id),
    )
    env.cr.execute(
        "UPDATE purchase_order SET dest_address_id = %s WHERE id = %s",
        (purchase_address.id, first.id),
    )
    env.cr.execute(
        "UPDATE purchase_order SET dest_address_id = NULL WHERE id = %s",
        (second.id,),
    )
env.cr.commit()
