# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def res_partner_pickup_location_data(env):
    """
    v19 kept the pickup point on the sale order (pickup_location_data of
    delivery) and created a delivery address flagged is_pickup_location when
    the order was confirmed. v20 keeps the data on that address, where shipping
    connectors read it. Take it from the latest order delivered to the address
    that has pickup point data (v19 emptied it when the delivery method was
    removed; only a non-empty object is pickup point data). Delivery addresses
    not flagged as pickup point, which v19 also reused for such orders, keep no
    pickup point data.
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE res_partner rp
        SET pickup_location_data = latest.pickup_location_data
        FROM (
            SELECT DISTINCT ON (so.partner_shipping_id)
                so.partner_shipping_id, so.pickup_location_data
            FROM sale_order so
            WHERE jsonb_typeof(so.pickup_location_data) = 'object'
            AND so.pickup_location_data != '{}'::jsonb
            ORDER BY so.partner_shipping_id, so.date_order DESC, so.id DESC
        ) latest
        WHERE latest.partner_shipping_id = rp.id
        AND rp.is_pickup_location
        AND rp.pickup_location_data IS NULL
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    res_partner_pickup_location_data(env)
