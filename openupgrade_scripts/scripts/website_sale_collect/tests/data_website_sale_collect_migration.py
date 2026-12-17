from datetime import timedelta

from odoo import Command, fields

env = locals().get("env")
provider = env.ref("website_sale_collect.payment_provider_on_site", False)
if provider and "OU20" not in (provider.pending_msg or ""):
    provider.pending_msg = "<p>OU20 pay at the counter</p>"
    # as nobody used it
    env.flush_all()
    env.cr.execute(
        "UPDATE payment_provider SET state = 'disabled' WHERE id = %s",
        (provider.id,),
    )

# pickup points of the in-store delivery method (the delivery method with pickup
# points of the community edition)
ICP = env["ir.config_parameter"]
PICKUP_KEY = "openupgrade_test_website_sale_collect.pickup"
if not ICP.get_param(PICKUP_KEY):
    service = env["product.product"].create(
        {"name": "OU20 collect delivery", "type": "service"}
    )
    in_store, fixed = env["delivery.carrier"].create(
        [
            {
                "name": "OU20 collect in store",
                "delivery_type": "in_store",
                "product_id": service.id,
            },
            {"name": "OU20 collect fixed", "product_id": service.id},
        ]
    )
    warehouse = env["stock.warehouse"].search(
        [("company_id", "=", env.company.id)], limit=1
    )
    belgium = env.ref("base.be")
    customer = env["res.partner"].create(
        {"name": "OU20 collect customer", "country_id": belgium.id}
    )
    # a v19 pickup point address: its order with a delivery method with pickup
    # points counts first, even if an order with another delivery method is
    # later
    pickup_address = env["res.partner"].create(
        {
            "name": "OU20 collect pickup point",
            "parent_id": customer.id,
            "type": "delivery",
            "street": "OU20 collect street 1",
            "city": "OU20 collect city",
            "zip": "1000",
            "country_id": belgium.id,
            "is_pickup_location": True,
        }
    )
    for carrier, days_ago in ((in_store, 3), (fixed, 1)):
        env["sale.order"].create(
            {
                "partner_id": customer.id,
                "partner_shipping_id": pickup_address.id,
                "carrier_id": carrier.id,
                "date_order": fields.Datetime.now() - timedelta(days=days_ago),
            }
        )
    # a cart with a chosen store, whose address v19 only created on
    # confirmation; in a country with its own fiscal position
    iceland = env.ref("base.is")
    fiscal_position = env["account.fiscal.position"].create(
        {"name": "OU20 collect Iceland", "auto_apply": True, "country_id": iceland.id}
    )
    product = env["product.product"].create(
        {"name": "OU20 collect product", "list_price": 10.0}
    )
    pickup_location_data = {
        "id": warehouse.id,
        "name": "OU20 collect store",
        "street": "OU20 store street 1",
        "city": "OU20 store city",
        "zip_code": "101",
        "country_code": "IS",
    }
    cart = env["sale.order"].create(
        {
            "partner_id": customer.id,
            "carrier_id": in_store.id,
            "order_line": [Command.create({"product_id": product.id})],
        }
    )
    cart.pickup_location_data = pickup_location_data
    # its fiscal position and taxes before the migration
    ICP.set_param(
        "openupgrade_test_website_sale_collect.cart_taxes",
        ",".join(
            str(record_id)
            for record_id in [cart.fiscal_position_id.id or 0]
            + cart.order_line.tax_ids.ids
        ),
    )
    # a quotation still delivered to the pickup point address of another
    # in-store delivery method (set back to quotation and changed), whose
    # confirmed order gives that address its delivery method
    other_in_store = env["delivery.carrier"].create(
        {
            "name": "OU20 collect other store",
            "delivery_type": "in_store",
            "product_id": service.id,
        }
    )
    other_address = env["res.partner"].create(
        {
            "name": "OU20 collect other pickup point",
            "parent_id": customer.id,
            "type": "delivery",
            "street": "OU20 collect street 2",
            "city": "OU20 collect city",
            "zip": "1000",
            "country_id": belgium.id,
            "is_pickup_location": True,
        }
    )
    confirmed, changed = env["sale.order"].create(
        [
            {
                "partner_id": customer.id,
                "partner_shipping_id": other_address.id,
                "carrier_id": other_in_store.id,
            },
            {
                "partner_id": customer.id,
                "partner_shipping_id": other_address.id,
                "carrier_id": in_store.id,
            },
        ]
    )
    changed.pickup_location_data = dict(
        pickup_location_data,
        name="OU20 collect store again",
        street="OU20 store street 2",
    )
    env.flush_all()
    env.cr.execute(
        "UPDATE sale_order SET state = 'sale' WHERE id = %s", (confirmed.id,)
    )
    ICP.set_param(
        PICKUP_KEY,
        ",".join(
            str(record.id)
            for record in (
                customer,
                pickup_address,
                in_store,
                cart,
                product,
                fiscal_position,
                other_address,
                other_in_store,
                changed,
            )
        ),
    )
env.cr.commit()
