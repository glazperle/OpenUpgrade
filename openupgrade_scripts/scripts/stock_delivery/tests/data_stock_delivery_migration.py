from datetime import timedelta

from odoo import fields

env = locals().get("env")


def pickup_data(ident):
    return {
        "id": ident,
        "name": f"OU20 pickup point {ident}",
        "street": "OU20 Test Street 1",
        "city": "OU20 Test City",
        "zip_code": "1000",
        "country_code": "BE",
    }


def address(name, parent, is_pickup_location):
    return env["res.partner"].create(
        {
            "name": name,
            "parent_id": parent.id,
            "type": "delivery",
            "street": "OU20 Test Street 1",
            "city": "OU20 Test City",
            "zip": "1000",
            "country_id": belgium.id,
            "is_pickup_location": is_pickup_location,
        }
    )


def order(partner, shipping, data, days_ago):
    sale_order = env["sale.order"].create(
        {
            "partner_id": partner.id,
            "partner_shipping_id": shipping.id,
            "date_order": fields.Datetime.now() - timedelta(days=days_ago),
        }
    )
    sale_order.pickup_location_data = data
    return sale_order


if not env["product.attribute"].search([("name", "=", "OU20 edition")]):
    belgium = env.ref("base.be")
    attribute = env["product.attribute"].create(
        {
            "name": "OU20 edition",
            "value_ids": [
                (0, 0, {"name": "OU20 first"}),
                (0, 0, {"name": "OU20 second"}),
            ],
        }
    )
    templates = env["product.template"].create(
        [
            {
                "name": name,
                "type": "consu",
                "hs_code": "49019900",
                "country_of_origin": belgium.id,
                "attribute_line_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": attribute.id,
                            "value_ids": [(6, 0, attribute.value_ids.ids)],
                        },
                    )
                ],
            }
            for name in ("OU20 customs",)
        ]
    )
    templates[0].product_variant_ids[1].active = False

    customer = env["res.partner"].create({"name": "OU20 pickup customer"})
    # a pickup point address with two orders: the latest one counts
    pickup = address("OU20 pickup point", customer, True)
    order(customer, pickup, pickup_data("OU20-0"), 2)
    order(customer, pickup, pickup_data("OU20-1"), 1)
    # a pickup point address whose latest order has an empty pickup point
    pickup_reset = address("OU20 pickup point reset", customer, True)
    order(customer, pickup_reset, pickup_data("OU20-2"), 2)
    order(customer, pickup_reset, {}, 1)
    # an ordinary delivery address v19 reused for an order to a pickup point
    reused = address("OU20 reused address", customer, False)
    order(customer, reused, pickup_data("OU20-3"), 1)
env.cr.commit()
