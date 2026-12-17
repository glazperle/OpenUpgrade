# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""
pos_stock is new in v20 and gets installed automatically during the migration
(point_of_sale depended on stock_account in v19), so this script runs on its
installation.
"""

from openupgradelib import openupgrade

_moved_fields = {
    "pos.config": [
        "picking_policy",
        "picking_type_id",
        "route_id",
        "ship_later",
        "warehouse_id",
    ],
    "pos.order": [
        "failed_pickings",
        "picking_count",
        "picking_ids",
        "picking_type_id",
        "shipping_date",
        "stock_reference_ids",
    ],
    "pos.order.line": ["pack_lot_ids"],
    "pos.pack.operation.lot": [
        "lot_name",
        "order_id",
        "pos_order_line_id",
        "product_id",
    ],
    "pos.session": [
        "failed_pickings",
        "picking_count",
        "picking_ids",
        "update_stock_at_closing",
    ],
    "res.company": ["point_of_sale_update_stock_quantities"],
    "stock.picking": ["pos_order_id", "pos_session_id"],
    "stock.picking.type": ["has_stock_reports_to_print"],
    "stock.reference": ["pos_order_ids"],
    "stock.warehouse": ["pos_type_id"],
}


@openupgrade.migrate(no_version=True)
def migrate(env, version):
    """
    The stock part of point_of_sale moved to pos_stock. Move the definitions of
    the model and the fields, otherwise the fields of the point_of_sale models
    keep a second definition in point_of_sale after the migration
    """
    openupgrade.update_module_moved_models(
        env.cr, "pos.pack.operation.lot", "point_of_sale", "pos_stock"
    )
    for model, fields in _moved_fields.items():
        openupgrade.update_module_moved_fields(
            env.cr, model, fields, "point_of_sale", "pos_stock"
        )
