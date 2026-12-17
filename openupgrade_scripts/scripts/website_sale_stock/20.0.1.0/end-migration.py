# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json
import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)


def sale_order_pickup_location(env):
    """
    v19 kept the pickup point chosen on a quotation or cart in the order
    (pickup_location_data of delivery) and only created its address on
    confirmation. v20 creates the address on the choice (set_pickup_location,
    with pickup_delivery_method_id) and delivers the order there. Choose the
    pickup point again for the open quotations and carts, as v20 does, so that
    it isn't lost: this creates or finds the address under the customer and
    sets it as delivery address, which recomputes the fiscal position like a
    choice in v20 (website_sale_collect also sets the warehouse of the store).
    This also applies to quotations still delivered to the pickup point address
    of another delivery method or pickup point (e.g. set back to quotation and
    changed). Run at the end, so that every module that extends the choice is
    loaded. Orders whose delivery method doesn't support pickup points in v20
    are reported.
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "sale_order", "pickup_location_data"):
        return
    # orders delivered to the pickup point address of their delivery method and
    # pickup point already (also after a second run) are left alone
    cr.execute(
        """
        SELECT so.id, so.pickup_location_data
        FROM sale_order so
        LEFT JOIN res_partner rp ON rp.id = so.partner_shipping_id
        WHERE so.state IN ('draft', 'sent')
            AND so.carrier_id IS NOT NULL
            AND jsonb_typeof(so.pickup_location_data) = 'object'
            AND so.pickup_location_data != '{}'::jsonb
            AND (
                rp.pickup_delivery_method_id IS DISTINCT FROM so.carrier_id
                OR rp.pickup_location_data IS DISTINCT FROM so.pickup_location_data
            )
        ORDER BY so.id
        """
    )
    not_set = []
    for order_id, pickup_location_data in cr.fetchall():
        order = env["sale.order"].browse(order_id)
        order = order.with_company(order.company_id)
        if not order.is_pickup_required:
            not_set.append(order_id)
            continue
        try:
            with cr.savepoint():
                order.set_pickup_location(json.dumps(pickup_location_data))
        except Exception as error:  # noqa: BLE001
            env.invalidate_all()
            _logger.warning(
                "The pickup point of the order %s could not be set: %s",
                order_id,
                error,
            )
            not_set.append(order_id)
            continue
        if order.partner_shipping_id.pickup_delivery_method_id != order.carrier_id:
            not_set.append(order_id)
    if not_set:
        openupgrade.message(
            cr,
            "website_sale_stock",
            "sale_order",
            "partner_shipping_id",
            "The pickup point of the open quotations %s could not be chosen again "
            "(delivery method without pickup points in v20, or incomplete data); "
            "choose it again before confirming them",
            not_set,
        )


@openupgrade.migrate()
def migrate(env, version):
    sale_order_pickup_location(env)
