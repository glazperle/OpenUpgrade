env = locals().get("env")
params = env["ir.config_parameter"].sudo()
dozen = env.ref("uom.product_uom_dozen")

# attributes with exclusions within the template and towards another template
color, size = env["product.attribute"].create(
    [
        {
            "name": "OU20 color",
            "value_ids": [(0, 0, {"name": "OU20 red"}), (0, 0, {"name": "OU20 blue"})],
        },
        {
            "name": "OU20 size",
            "value_ids": [(0, 0, {"name": "OU20 S"}), (0, 0, {"name": "OU20 M"})],
        },
    ]
)
template, other = env["product.template"].create(
    [
        {
            "name": "OU20 shirt",
            "list_price": 100,
            "attribute_line_ids": [
                (
                    0,
                    0,
                    {
                        "attribute_id": color.id,
                        "value_ids": [(6, 0, color.value_ids.ids)],
                    },
                ),
                (
                    0,
                    0,
                    {
                        "attribute_id": size.id,
                        "value_ids": [(6, 0, size.value_ids.ids)],
                    },
                ),
            ],
        },
        {
            "name": "OU20 cap",
            "attribute_line_ids": [
                (
                    0,
                    0,
                    {
                        "attribute_id": size.id,
                        "value_ids": [(6, 0, size.value_ids.ids)],
                    },
                ),
            ],
        },
    ]
)
ptavs = template.attribute_line_ids.product_template_value_ids
red = ptavs.filtered(lambda v: v.name == "OU20 red")
medium = ptavs.filtered(lambda v: v.name == "OU20 M")
other_medium = other.attribute_line_ids.product_template_value_ids.filtered(
    lambda v: v.name == "OU20 M"
)
red.price_extra = 5
red.write(
    {
        "exclude_for": [
            (0, 0, {"product_tmpl_id": template.id, "value_ids": [(6, 0, medium.ids)]}),
            (
                0,
                0,
                {"product_tmpl_id": other.id, "value_ids": [(6, 0, other_medium.ids)]},
            ),
        ]
    }
)

# a template with one active and one archived variant: the barcode of the active one
single = env["product.template"].create(
    {
        "name": "OU20 single active",
        "attribute_line_ids": [
            (
                0,
                0,
                {"attribute_id": color.id, "value_ids": [(6, 0, color.value_ids.ids)]},
            ),
        ],
    }
)
single.product_variant_ids[0].barcode = "OU20-BARCODE-1"
single.product_variant_ids[1].active = False

# an archived template with its only variant
archived = env["product.template"].create(
    {"name": "OU20 archived single", "barcode": "OU20-BARCODE-2"}
)
archived.active = False

# supplier price in dozens
env["product.supplierinfo"].create(
    {
        "partner_id": env["res.partner"].create({"name": "OU20 product partner"}).id,
        "product_tmpl_id": template.id,
        "product_uom_id": dozen.id,
        "price": 50,
    }
)

# pricelist rules of every v19 kind, prices kept to compare after the migration
pricelist = env["product.pricelist"].create({"name": "OU20 pricelist"})
products = env["product.product"].create(
    [
        {"name": f"OU20 priced {i}", "list_price": 100, "standard_price": 60}
        for i in range(4)
    ]
)
env["product.pricelist.item"].create(
    [
        {
            "pricelist_id": pricelist.id,
            "applied_on": "0_product_variant",
            "product_id": products[0].id,
            "compute_price": "percentage",
            "percent_price": 10,
            # left from an earlier formula, v19 ignores them for a percentage
            "price_surcharge": 3,
            "price_round": 1,
            "price_min_margin": 50,
            "price_max_margin": 60,
        },
        {
            "pricelist_id": pricelist.id,
            "applied_on": "0_product_variant",
            "product_id": products[1].id,
            "compute_price": "formula",
            "price_discount": 15,
            "price_surcharge": 2,
            "price_round": 0.5,
        },
        {
            "pricelist_id": pricelist.id,
            "applied_on": "0_product_variant",
            "product_id": products[2].id,
            "compute_price": "formula",
            "price_discount": -20,
            "price_min_margin": 5,
            "price_max_margin": 30,
        },
        {
            "pricelist_id": pricelist.id,
            "applied_on": "0_product_variant",
            "product_id": products[3].id,
            "compute_price": "formula",
            "base": "standard_price",
            "price_markup": 25,
        },
    ]
)
for product in products:
    params.set_param(
        f"ou20.product.price.{product.name}",
        repr(round(pricelist._get_product_price(product, 1.0), 2)),
    )
env.cr.commit()
