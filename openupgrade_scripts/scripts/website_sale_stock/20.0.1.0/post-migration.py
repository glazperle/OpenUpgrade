# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql


def product_stock_notification(env):
    """
    The partners to notify when a product is back in stock were a many2many
    of the product in v19 (stock_notification_partner_ids); v20 has the model
    product.stock.notification of website_sale, per website. The website is
    the one of the product, else the one of the partner if it sells for the
    company of the product, else the first website of that company (or of any
    company).
    """
    if not openupgrade.table_exists(env.cr, "stock_notification_product_partner_rel"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        INSERT INTO product_stock_notification_rel
            (product_id, partner_id, website_id,
            create_uid, create_date, write_uid, write_date)
        SELECT rel.product_product_id, rel.res_partner_id,
            COALESCE(
                pt.website_id,
                (
                    SELECT w.id FROM website w
                    WHERE w.id = rp.website_id
                        AND (pt.company_id IS NULL OR w.company_id = pt.company_id)
                ),
                (
                    SELECT w.id FROM website w
                    WHERE w.company_id = pt.company_id
                    ORDER BY w.sequence, w.id LIMIT 1
                ),
                (SELECT w.id FROM website w ORDER BY w.sequence, w.id LIMIT 1)
            ),
            1, now() AT TIME ZONE 'UTC', 1, now() AT TIME ZONE 'UTC'
        FROM stock_notification_product_partner_rel rel
        JOIN res_partner rp ON rp.id = rel.res_partner_id
        JOIN product_product pp ON pp.id = rel.product_product_id
        JOIN product_template pt ON pt.id = pp.product_tmpl_id
        WHERE EXISTS (SELECT 1 FROM website)
        ON CONFLICT DO NOTHING
        """,
    )


def res_partner_pickup_delivery_method(env):
    """
    v19 flagged the pickup point addresses it created on the confirmation of
    an order with a pickup point (is_pickup_location of delivery). v20 links
    them to the delivery method that generated them (pickup_delivery_method_id):
    this keeps them out of the delivery addresses of the customer, finds them
    again when the same pickup point is chosen, and transfers with a pickup
    delivery method can only be confirmed and validated with a pickup point
    address of that method. The method is the one of an order delivered to the
    address: delivery methods with pickup points first, then confirmed orders,
    then orders with pickup point data (the order the post-migration of
    stock_delivery takes them from), then the latest. Flagged addresses without
    an order with a delivery method keep none. v19 could use an address with
    several pickup delivery methods: open transfers to it with another one are
    reported, their pickup point has to be chosen again.
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "res_partner", "is_pickup_location"):
        return
    # computed in python; the in-store method of website_sale_collect, which
    # loads after this module, supports pickup points as well
    carriers = env["delivery.carrier"].with_context(active_test=False).search([])
    pickup_carrier_ids = tuple(carriers.filtered("support_pickup_locations").ids)
    cr.execute("SELECT id FROM delivery_carrier WHERE delivery_type = 'in_store'")
    pickup_carrier_ids += tuple(row[0] for row in cr.fetchall())
    pickup_carrier_ids = pickup_carrier_ids or (0,)
    has_pickup_data = sql.SQL("FALSE")
    if openupgrade.column_exists(cr, "sale_order", "pickup_location_data"):
        has_pickup_data = sql.SQL(
            """COALESCE(
                jsonb_typeof(so.pickup_location_data) = 'object'
                AND so.pickup_location_data != '{}'::jsonb,
                FALSE
            )"""
        )
    openupgrade.logged_query(
        cr,
        sql.SQL(
            """
            UPDATE res_partner rp
            SET pickup_delivery_method_id = latest.carrier_id
            FROM (
                SELECT DISTINCT ON (so.partner_shipping_id)
                    so.partner_shipping_id, so.carrier_id
                FROM sale_order so
                WHERE so.carrier_id IS NOT NULL
                ORDER BY so.partner_shipping_id,
                    so.carrier_id IN %(pickup_carrier_ids)s DESC,
                    so.state = 'sale' DESC, so.state != 'cancel' DESC,
                    {has_pickup_data} DESC, so.date_order DESC, so.id DESC
            ) latest
            WHERE latest.partner_shipping_id = rp.id
                AND rp.is_pickup_location
                AND rp.pickup_delivery_method_id IS NULL
            """
        ).format(has_pickup_data=has_pickup_data),
        {"pickup_carrier_ids": pickup_carrier_ids},
    )
    cr.execute(
        """
        SELECT COUNT(*) FROM res_partner
        WHERE is_pickup_location AND pickup_delivery_method_id IS NULL
        """
    )
    count = cr.fetchone()[0]
    if count:
        openupgrade.message(
            cr,
            "website_sale_stock",
            "res_partner",
            "pickup_delivery_method_id",
            "%s pickup point addresses have no order with a delivery method; "
            "v20 lists them with the delivery addresses of their customer",
            count,
        )
    cr.execute(
        """
        SELECT ARRAY_AGG(sp.id ORDER BY sp.id) FROM stock_picking sp
        JOIN res_partner rp ON rp.id = sp.partner_id
        WHERE sp.state NOT IN ('done', 'cancel')
            AND sp.carrier_id IN %s
            AND rp.is_pickup_location
            AND sp.carrier_id IS DISTINCT FROM rp.pickup_delivery_method_id
        """,
        (pickup_carrier_ids,),
    )
    picking_ids = cr.fetchone()[0]
    if picking_ids:
        openupgrade.message(
            cr,
            "website_sale_stock",
            "stock_picking",
            "partner_id",
            "The open transfers %s go to a pickup point address of another "
            "delivery method; choose their pickup point again to confirm or "
            "validate them",
            picking_ids,
        )


@openupgrade.migrate()
def migrate(env, version):
    product_stock_notification(env)
    res_partner_pickup_delivery_method(env)
