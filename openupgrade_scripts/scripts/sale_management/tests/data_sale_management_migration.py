env = locals().get("env")
Template = env["sale.order.template"]
if not Template.search([("name", "=like", "OU20 template %")]):
    templates = Template.create(
        [
            # shared, so that the new company may use it
            {"name": "OU20 template without payment", "company_id": False},
            {"name": "OU20 template with payment"},
        ]
    )
    env.flush_all()
    env.cr.execute(
        """
        UPDATE sale_order_template
        SET require_payment = (id = %s), prepayment_percent = 0.5
        WHERE id IN %s
        """,
        (templates[1].id, tuple(templates.ids)),
    )
    # the default quotation template of a company
    company = env["res.company"].create({"name": "OU20 template company"})
    company.sale_order_template_id = templates[0]
    # a group added by hand to a menu whose v19 group is dropped stays
    hand_added_group = env["res.groups"].create(
        {"name": "OU20 hand-added quotation template menu group"}
    )
    env.ref("sale_management.sale_order_template_menu").group_ids = [
        (4, hand_added_group.id)
    ]
env.cr.commit()
# columns of v13 that v14 dropped, a database upgraded from v13 still has them
if not Template.search([("name", "=", "OU20 left over")]):
    env.cr.execute(
        """
        ALTER TABLE sale_order_template_line
        ADD COLUMN IF NOT EXISTS discount numeric,
        ADD COLUMN IF NOT EXISTS price_unit numeric
        """
    )
    leftover_template = Template.create(
        {
            "name": "OU20 left over",
            "sale_order_template_line_ids": [
                (
                    0,
                    0,
                    {
                        "product_id": env["product.product"]
                        .create({"name": "OU20 left over"})
                        .id
                    },
                )
            ],
        }
    )
    env.flush_all()
    env.cr.execute(
        """
        UPDATE sale_order_template_line SET discount=10, price_unit=42
        WHERE sale_order_template_id=%s
        """,
        (leftover_template.id,),
    )
env.cr.commit()
