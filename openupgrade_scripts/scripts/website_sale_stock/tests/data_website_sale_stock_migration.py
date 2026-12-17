from datetime import timedelta

from odoo import Command, fields

env = locals().get("env")
ICP = env["ir.config_parameter"]
KEY = "openupgrade_test_website_sale_stock.ids"
if not ICP.get_param(KEY):
    product = env["product.product"].create(
        {"name": "OU20 sold out", "is_storable": True, "is_published": True}
    )
    partner = env["res.partner"].create(
        {"name": "OU20 waiting customer", "email": "ou20.waiting@example.com"}
    )
    product.stock_notification_partner_ids = [Command.link(partner.id)]
    ICP.set_param(KEY, f"{product.id},{partner.id}")
PICKUP_KEY = "openupgrade_test_website_sale_stock.pickup"
if not ICP.get_param(PICKUP_KEY):
    belgium = env.ref("base.be")
    service = env["product.product"].create(
        {"name": "OU20 shop pickup delivery", "type": "service"}
    )
    carrier_old, carrier_new = env["delivery.carrier"].create(
        [
            {"name": "OU20 shop pickup carrier old", "product_id": service.id},
            {"name": "OU20 shop pickup carrier new", "product_id": service.id},
        ]
    )
    customer = env["res.partner"].create({"name": "OU20 shop pickup customer"})

    def address(name, is_pickup_location):
        return env["res.partner"].create(
            {
                "name": name,
                "parent_id": customer.id,
                "type": "delivery",
                "street": f"{name} street 1",
                "city": "OU20 shop city",
                "zip": "1000",
                "country_id": belgium.id,
                "is_pickup_location": is_pickup_location,
            }
        )

    def order(shipping, carrier, pickup_location_data, days_ago):
        sale_order = env["sale.order"].create(
            {
                "partner_id": customer.id,
                "partner_shipping_id": shipping.id,
                "carrier_id": carrier.id,
                "date_order": fields.Datetime.now() - timedelta(days=days_ago),
            }
        )
        sale_order.pickup_location_data = pickup_location_data
        return sale_order

    def pickup_data(shipping):
        return {
            "id": f"OU20-{shipping.id}",
            "name": shipping.name,
            "street": shipping.street,
            "city": shipping.city,
            "zip_code": shipping.zip,
            "country_code": "BE",
        }

    # a pickup point address: the latest order with pickup point data counts,
    # not a later one without
    latest = address("OU20 shop pickup point latest", True)
    order(latest, carrier_old, pickup_data(latest), 3)
    order(latest, carrier_new, pickup_data(latest), 2)
    order(latest, carrier_old, {}, 1)
    # a pickup point address whose order has no pickup point data
    fallback = address("OU20 shop pickup point fallback", True)
    order(fallback, carrier_old, {}, 1)
    # a pickup point address without order
    orphan = address("OU20 shop pickup point orphan", True)
    # a cancelled order counts after the others, even if it is the latest
    cancelled = address("OU20 shop pickup point cancelled", True)
    order(cancelled, carrier_old, pickup_data(cancelled), 3)
    order(cancelled, carrier_new, pickup_data(cancelled), 1).action_cancel()
    # an ordinary delivery address v19 reused for an order to a pickup point
    ordinary = address("OU20 shop delivery address", False)
    order(ordinary, carrier_new, pickup_data(ordinary), 1)
    ICP.set_param(
        PICKUP_KEY,
        ",".join(
            str(record.id)
            for record in (
                customer,
                latest,
                fallback,
                orphan,
                ordinary,
                carrier_old,
                carrier_new,
                cancelled,
            )
        ),
    )
env.cr.commit()
