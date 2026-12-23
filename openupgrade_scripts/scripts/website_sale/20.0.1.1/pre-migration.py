# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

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


def suggested_products_list_view(env):
    """
    website_sale.suggested_products_list extended cart_lines in v19; in v20 it
    is a template of its own which cart_lines calls. The module data has no
    inherit_id any more, so it does not reset the old one, and cart_lines (and
    all that extends it) becomes invalid.

    The copies of the websites:
    - below a cart_lines customized for the website, which keeps its v19
      content: keep the extension too, under another key, as the update and the
      end-migration of website give the copies of a key its v20 content;
    - archived to hide the suggestions: v20 has no option for that and ignores
      archived copies, make it an active, empty template;
    - others: detach, with the content of the generic view, which the update
      refreshes on both. A customized v19 extension is no v20 template.
    """
    cr = env.cr
    view = env.ref("website_sale.suggested_products_list", False)
    if not view or not view.inherit_id:
        return
    key = "website_sale.suggested_products_list"
    openupgrade.logged_query(
        cr,
        """
        UPDATE ir_ui_view v
        SET key = 'website_sale.openupgrade_legacy_suggested_products_list'
        FROM ir_ui_view parent, ir_ui_view generic_parent
        WHERE v.key = %s
            AND v.website_id IS NOT NULL
            AND parent.id = v.inherit_id
            AND parent.website_id IS NOT NULL
            AND generic_parent.id = %s
            AND parent.arch_db->>'en_US'
                IS DISTINCT FROM generic_parent.arch_db->>'en_US'
        """,
        (key, view.inherit_id.id),
    )
    cr.execute(
        """
        SELECT v.id, v.website_id, v.arch_db->>'en_US'
        FROM ir_ui_view v
        JOIN ir_ui_view generic ON generic.id = %s
        WHERE v.key = %s
            AND v.website_id IS NOT NULL
            AND v.active
            AND v.arch_db->>'en_US' IS DISTINCT FROM generic.arch_db->>'en_US'
        """,
        (view.id, key),
    )
    for view_id, website_id, arch in cr.fetchall():
        openupgrade.message(
            cr,
            "website_sale",
            "ir_ui_view",
            "arch_db",
            "the customized suggested products of the cart (view %s, website %s) "
            "are replaced by the standard ones, the v19 content was: %s",
            view_id,
            website_id,
            arch,
        )
    # website marks the copies its end-migration resets to the generic view
    mark = openupgrade.get_legacy_name("cow_equal_to_upstream")
    if openupgrade.column_exists(cr, "ir_ui_view", mark):
        openupgrade.logged_query(
            cr,
            sql.SQL(
                """
                UPDATE ir_ui_view SET {} = NULL
                WHERE key = %s AND website_id IS NOT NULL AND NOT active
                """
            ).format(sql.Identifier(mark)),
            (key,),
        )
    openupgrade.logged_query(
        cr,
        """
        UPDATE ir_ui_view v
        SET inherit_id = NULL,
            mode = 'primary',
            active = TRUE,
            arch_db = CASE
                WHEN v.active THEN generic.arch_db
                ELSE jsonb_build_object(
                    'en_US', '<t t-name="website_sale.suggested_products_list"/>'
                )
            END
        FROM ir_ui_view generic
        WHERE generic.id = %s AND v.key = %s AND v.website_id IS NOT NULL
        """,
        (view.id, key),
    )
    openupgrade.logged_query(
        cr,
        "UPDATE ir_ui_view SET inherit_id = NULL, mode = 'primary' WHERE id = %s",
        (view.id,),
    )
    env.invalidate_all()


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.rename_xmlids(env.cr, _renamed_xmlids)
    ir_cron_abandoned_availability(env)
    product_wishlist_unique(env)
    suggested_products_list_view(env)
