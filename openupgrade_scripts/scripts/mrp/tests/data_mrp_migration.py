env = locals().get("env")
company = env.ref("base.main_company")
warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
unit = env.ref("uom.product_uom_unit")
dozen = env.ref("uom.product_uom_dozen")

# the allocation report of manufacturing orders for this user only (setting off)
env["res.users"].with_context(no_reset_password=True).create(
    {
        "name": "OU20 mrp manager",
        "login": "ou20_mrp_manager",
        "group_ids": [
            (
                6,
                0,
                (
                    env.ref("mrp.group_mrp_manager")
                    | env.ref("mrp.group_mrp_reception_report")
                ).ids,
            )
        ],
    }
)
manufacturing_type = warehouse.manu_type_id
manufacturing_type.write(
    {
        "auto_show_reception_report": True,
        "done_mrp_lot_label_to_print": "zpl",
        "generated_mrp_lot_label_to_print": "pdf",
    }
)

component, finished, byproduct, lot_product = env["product.product"].create(
    [
        {"name": "OU20 mrp component", "type": "consu", "uom_id": unit.id},
        {"name": "OU20 mrp finished", "type": "consu", "uom_id": unit.id},
        {"name": "OU20 mrp byproduct", "type": "consu", "uom_id": unit.id},
        {
            "name": "OU20 mrp lot product",
            "type": "consu",
            "is_storable": True,
            "tracking": "lot",
            "uom_id": unit.id,
        },
    ]
)

# units of measure that differ from the units of the products
workcenter = env["mrp.workcenter"].create(
    {
        "name": "OU20 workcenter",
        "capacity_ids": [
            (
                0,
                0,
                {"product_id": finished.id, "product_uom_id": dozen.id, "capacity": 3},
            )
        ],
    }
)
bom = env["mrp.bom"].create(
    {
        "product_tmpl_id": finished.product_tmpl_id.id,
        "product_qty": 1,
        "product_uom_id": dozen.id,
        "consumption": "strict",
        "bom_line_ids": [
            (
                0,
                0,
                {
                    "product_id": component.id,
                    "product_qty": 2,
                    "product_uom_id": dozen.id,
                },
            )
        ],
        "byproduct_ids": [
            (
                0,
                0,
                {
                    "product_id": byproduct.id,
                    "product_qty": 1,
                    "product_uom_id": dozen.id,
                },
            )
        ],
        "operation_ids": [
            (
                0,
                0,
                {
                    "name": "OU20 cut",
                    "workcenter_id": workcenter.id,
                    "time_cycle_manual": 30,
                },
            ),
            (
                0,
                0,
                {
                    "name": "OU20 pack",
                    "workcenter_id": workcenter.id,
                    "time_cycle_manual": 15,
                },
            ),
        ],
    }
)
productions = env["mrp.production"].create(
    [
        {
            "product_id": finished.id,
            "bom_id": bom.id,
            "product_qty": 2,
            "product_uom_id": dozen.id,
            "origin": "OU20 partly planned",
        },
        {
            "product_id": finished.id,
            "bom_id": bom.id,
            "product_qty": 1,
            "product_uom_id": dozen.id,
            "origin": "OU20 planned",
        },
    ]
)
productions.action_confirm()
partly_planned, planned = productions
first_wo, second_wo = partly_planned.workorder_ids.sorted("id")
env.flush_all()
# v19: an order is planned when one of its work orders is
env.cr.execute(
    """
    UPDATE mrp_workorder
    SET date_start = '2026-01-05 08:00', date_finished = '2026-01-05 09:00',
        duration = 12.5
    WHERE id = %s
    """,
    (first_wo.id,),
)
env.cr.execute(
    """
    UPDATE mrp_workorder
    SET date_start = NULL, date_finished = NULL, duration = 7.5
    WHERE id = %s
    """,
    (second_wo.id,),
)
env.cr.execute(
    """
    UPDATE mrp_workorder
    SET date_start = '2026-01-06 08:00', date_finished = '2026-01-06 09:00'
    WHERE production_id = %s
    """,
    (planned.id,),
)
env.cr.execute(
    """
    UPDATE mrp_production SET is_planned = TRUE, location_final_id = %s
    WHERE id IN %s
    """,
    (warehouse.lot_stock_id.id, tuple(productions.ids)),
)
env.invalidate_all()

# state subtypes: a message and a follower
partner = env["res.partner"].create({"name": "OU20 mrp follower"})
partly_planned.message_subscribe(
    partner_ids=partner.ids, subtype_ids=env.ref("mrp.mrp_mo_in_confirmed").ids
)
partly_planned.message_post(
    body="OU20 mrp state message", subtype_xmlid="mrp.mrp_mo_in_done"
)

# draft scraps of the order: a component and a finished product
env["stock.scrap"].create(
    [
        {
            "product_id": component.id,
            "product_uom_id": unit.id,
            "scrap_qty": 3,
            "production_id": partly_planned.id,
        },
        {
            "product_id": finished.id,
            "product_uom_id": unit.id,
            "scrap_qty": 1,
            "production_id": partly_planned.id,
        },
    ]
)

# a draft unbuild order of a lot
lot_bom = env["mrp.bom"].create(
    {
        "product_tmpl_id": lot_product.product_tmpl_id.id,
        "product_qty": 1,
        "bom_line_ids": [(0, 0, {"product_id": component.id, "product_qty": 1})],
    }
)
lot = env["stock.lot"].create(
    {"name": "OU20-MRP-LOT", "product_id": lot_product.id, "company_id": company.id}
)
env["mrp.unbuild"].create(
    {
        "product_id": lot_product.id,
        "bom_id": lot_bom.id,
        "product_qty": 1,
        "product_uom_id": unit.id,
        "lot_id": lot.id,
    }
)

# a done order that put its product into a package (package history)
packed = env["product.product"].create(
    {
        "name": "OU20 mrp packed",
        "type": "consu",
        "is_storable": True,
        "uom_id": unit.id,
    }
)
packed_bom = env["mrp.bom"].create(
    {
        "product_tmpl_id": packed.product_tmpl_id.id,
        "product_qty": 1,
        "bom_line_ids": [(0, 0, {"product_id": component.id, "product_qty": 1})],
    }
)
packed_production = env["mrp.production"].create(
    {
        "product_id": packed.id,
        "bom_id": packed_bom.id,
        "product_qty": 1,
        "origin": "OU20 packed",
    }
)
packed_production.action_confirm()
packed_production.qty_producing = 1
packed_production._set_qty_producing()
packed_production.move_raw_ids.picked = True
package = env["stock.package"].create({"name": "OU20-MRP-PACK"})
packed_production.move_finished_ids.move_line_ids.result_package_id = package
packed_production.with_context(skip_consumption=True).button_mark_done()
assert packed_production.state == "done", packed_production.state
# an order without work orders that v19 kept as planned
# (a product without bill of materials, so that no work orders come with it)
unplanned = env["mrp.production"].create(
    {
        "product_id": env["product.product"]
        .create({"name": "OU20 mrp product without bom", "is_storable": True})
        .id,
        "bom_id": False,
        "product_qty": 1,
        "origin": "OU20 no work orders",
    }
)
assert not unplanned.workorder_ids, unplanned.workorder_ids
env.flush_all()
env.cr.execute(
    "UPDATE mrp_production SET is_planned = TRUE WHERE id = %s", (unplanned.id,)
)
env.cr.commit()
