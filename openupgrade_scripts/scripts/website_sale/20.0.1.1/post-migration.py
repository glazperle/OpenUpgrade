# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

_CATEGORY_DISPLAY_FIELDS = (
    "show_category_title",
    "show_category_description",
    "align_category_content",
)


def website_settings(env):
    """
    Shop settings of the websites renamed or reshaped in v20: the url of the
    contact us button, the abandoned cart email, and hiding Add to Cart for
    products without price (now one of the reasons to prevent the sale).
    """
    cr = env.cr
    if openupgrade.column_exists(cr, "website", "contact_us_button_url"):
        openupgrade.logged_query(
            cr,
            """
            UPDATE website SET contact_us_link_url = contact_us_button_url
            WHERE contact_us_button_url IS NOT NULL
            """,
        )
    if openupgrade.column_exists(cr, "website", "send_abandoned_cart_email"):
        openupgrade.logged_query(
            cr,
            """
            UPDATE website
            SET send_abandoned_cart_followup =
                COALESCE(send_abandoned_cart_email, FALSE)
            """,
        )
    if openupgrade.column_exists(cr, "website", "prevent_zero_price_sale"):
        openupgrade.logged_query(
            cr,
            """
            UPDATE website SET prevent_sale = TRUE, prevent_sale_for = 'zero_price'
            WHERE prevent_zero_price_sale
            """,
        )


def website_category_display(env):
    """
    Showing the title and the description of the categories on the shop page,
    and centering them, were options of each category; v20 has them per
    website. A website shows them if one of its categories did.
    """
    cr = env.cr
    for field in _CATEGORY_DISPLAY_FIELDS:
        if not openupgrade.column_exists(cr, "product_public_category", field):
            continue
        openupgrade.logged_query(
            cr,
            sql.SQL(
                """
                UPDATE website w SET {field} = sub.value
                FROM (
                    SELECT w2.id, bool_or(COALESCE(c.{field}, FALSE)) AS value
                    FROM website w2
                    JOIN product_public_category c
                        ON c.website_id IS NULL OR c.website_id = w2.id
                    GROUP BY w2.id
                ) sub
                WHERE sub.id = w.id
                """
            ).format(field=sql.Identifier(field)),
        )


def product_image_variant(env):
    """
    The images of a variant (product_variant_id) are images of its template
    in v20, restricted to the attribute values of the variant.
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "product_image", "product_variant_id"):
        return
    openupgrade.logged_query(
        cr,
        """
        UPDATE product_image pi
        SET product_tmpl_id = pp.product_tmpl_id
        FROM product_product pp
        WHERE pp.id = pi.product_variant_id AND pi.product_tmpl_id IS NULL
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        INSERT INTO product_image_attribute_value_rel
            (product_image_id, product_template_attribute_value_id)
        SELECT pi.id, comb.product_template_attribute_value_id
        FROM product_image pi
        JOIN product_variant_combination comb
            ON comb.product_product_id = pi.product_variant_id
        ON CONFLICT DO NOTHING
        """,
    )
    cr.execute(
        """
        SELECT pi.id, pi.product_tmpl_id FROM product_image pi
        WHERE pi.product_variant_id IS NOT NULL
        """
    )
    rows = cr.fetchall()
    if not rows:
        return
    # the ORM computed both fields when it created them, before the SQL above
    env.invalidate_all()
    images = env["product.image"].browse([row[0] for row in rows])
    variants = (
        env["product.product"]
        .with_context(active_test=False)
        .search([("product_tmpl_id", "in", list({row[1] for row in rows}))])
    )
    env.add_to_compute(images._fields["has_attribute_value"], images)
    env.add_to_compute(variants._fields["variant_image_ids"], variants)
    env.flush_all()


def product_document_product_page(env):
    """
    The documents published on the product page (shown_on_product_page) get
    their own value of attached_on_sale in v20, the only one that keeps them
    on the product page. v20 also shares these documents with the customer of
    every quotation and order of the product (portal and emails), so compared
    to v19, a published document that was
    - shared from the quotation ('quotation') keeps the same access;
    - shared on order confirmation ('sale_order') is shared from the
      quotation on;
    - not shared in sales ('hidden', or 'inside' of sale_pdf_quote_builder)
      is shared with the customers of the quotations and orders as well.
    This only applies to products published on the website, whose page showed
    the document to everybody already (v19 publishes documents of templates
    only). The documents of products not published
    were not reachable in v19: they keep their value, as do the documents not
    published on the product page.
    """
    cr = env.cr
    if not openupgrade.column_exists(cr, "product_document", "shown_on_product_page"):
        return
    openupgrade.logged_query(
        cr,
        """
        UPDATE product_document pd
        SET attached_on_sale = 'shown_on_product_page'
        FROM ir_attachment ia
        WHERE ia.id = pd.ir_attachment_id
            AND pd.shown_on_product_page
            AND ia.res_model = 'product.template'
            AND EXISTS (
                SELECT 1 FROM product_template pt
                WHERE pt.id = ia.res_id AND pt.is_published
            )
        """,
    )
    cr.execute(
        """
        SELECT COUNT(*) FROM product_document
        WHERE shown_on_product_page
            AND attached_on_sale IS DISTINCT FROM 'shown_on_product_page'
        """
    )
    count = cr.fetchone()[0]
    if count:
        openupgrade.message(
            cr,
            "website_sale",
            "product_document",
            "attached_on_sale",
            "%s documents published on the page of a product that is not published "
            "keep their value for sales; publish them on the product page again "
            "where wanted",
            count,
        )


def website_sale_published_date(env):
    """
    The records published in v19 get published_date (the date of the
    publication, v20 stamps it on publishing and sorts by it): the publish
    date of the products, else the creation date.
    """
    cr = env.cr
    for table, date_column in (
        ("product_template", "publish_date"),
        ("delivery_carrier", None),
        ("website_checkout_step", None),
    ):
        if not openupgrade.column_exists(cr, table, "is_published"):
            continue
        value = sql.SQL("create_date")
        if date_column and openupgrade.column_exists(cr, table, date_column):
            value = sql.SQL("COALESCE({}, create_date)").format(
                sql.Identifier(date_column)
            )
        openupgrade.logged_query(
            cr,
            sql.SQL(
                """
                UPDATE {table} SET published_date = {value}
                WHERE is_published AND published_date IS NULL
                """
            ).format(table=sql.Identifier(table), value=value),
        )


def ir_cron_send_abandoned_email_code(env):
    """
    The pre-migration gives the v19 abandoned cart cron the v20 xmlid (state
    kept); v20 calls another method, which the noupdate changes don't contain
    as the record is new under this xmlid
    """
    cron = env.ref("website_sale.ir_cron_send_abandoned_email", False)
    if cron:
        cron.code = "model._cron_send_abandoned_cart_email()"


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.load_data(
        env,
        "website_sale",
        "20.0.1.1/noupdate_changes.xml",
        xml_transformation_filename="20.0.1.1/noupdate_changes-transformation.xml",
    )
    openupgrade.delete_record_translations(
        env.cr,
        "website_sale",
        ["mail_template_sale_cart_recovery"],
        ["body_html", "subject"],
    )
    ir_cron_send_abandoned_email_code(env)
    website_settings(env)
    website_category_display(env)
    product_image_variant(env)
    product_document_product_page(env)
    website_sale_published_date(env)
