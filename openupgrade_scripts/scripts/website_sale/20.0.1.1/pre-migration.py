# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_renamed_xmlids = [
    # the snippet filter "Newest Products" is "Newest" in v20; pages refer to
    # the filter by its id
    (
        "website_sale.dynamic_snippet_newest_products_filter",
        "website_sale.dynamic_snippet_newest_arrivals_filter",
    ),
    (
        "website_sale.dynamic_filter_newest_products",
        "website_sale.dynamic_filter_newest_arrivals",
    ),
]


def ir_cron_abandoned_availability(env):
    """
    The cron website_sale.ir_cron_send_availability_email of v19 sent the
    abandoned cart emails; v20 calls it ir_cron_send_abandoned_email. The
    availability cron of website_sale_stock is website_sale's in v20. Both
    keep their state (active, next call) under the v20 xmlids, with their
    server actions.
    """
    for suffix in ("", "_ir_actions_server"):
        openupgrade.rename_xmlids(
            env.cr,
            [
                (
                    f"website_sale.ir_cron_send_availability_email{suffix}",
                    f"website_sale.ir_cron_send_abandoned_email{suffix}",
                ),
            ],
        )
        openupgrade.rename_xmlids(
            env.cr,
            [
                (
                    f"website_sale_stock.ir_cron_send_availability_email{suffix}",
                    f"website_sale.ir_cron_send_availability_email{suffix}",
                ),
            ],
        )


def product_wishlist_unique(env):
    """
    website_sale_wishlist is merged into website_sale; a product is once in
    the wishlist of a partner, no longer once per website. Keep the oldest
    active entry.
    """
    if not openupgrade.table_exists(env.cr, "product_wishlist"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        DELETE FROM product_wishlist w
        USING product_wishlist w2
        WHERE w.product_id = w2.product_id AND w.partner_id = w2.partner_id
            AND (
                COALESCE(w2.active, FALSE) AND NOT COALESCE(w.active, FALSE)
                OR COALESCE(w2.active, FALSE) = COALESCE(w.active, FALSE)
                AND w2.id < w.id
            )
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.rename_xmlids(env.cr, _renamed_xmlids)
    ir_cron_abandoned_availability(env)
    product_wishlist_unique(env)
