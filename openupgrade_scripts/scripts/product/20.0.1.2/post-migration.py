# Copyright 2026 Hunki Enterprises BV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def product_template_attribute_value_excluded_value_ids(env):
    """
    Fill product.template.attribute.value#excluded_value_ids
    from v19 product.template.attribute.exclusion. Only exclusions within the
    template of the value: v20 has no exclusions on other templates (v19 used
    them for optional products), and its domain allows only values of the
    same template.
    """
    if not openupgrade.table_exists(env.cr, "product_template_attribute_exclusion"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        INSERT INTO product_template_attribute_excluded_value_ids_rel
        (
            product_template_attribute_value_id,
            excluded_product_template_attribute_value_id
        )
        SELECT DISTINCT
            v19_exclusion.product_template_attribute_value_id,
            v19_exclusion_rel.product_template_attribute_value_id
        FROM
            product_attr_exclusion_value_ids_rel v19_exclusion_rel
        JOIN
            product_template_attribute_exclusion v19_exclusion
        ON
            v19_exclusion_rel.product_template_attribute_exclusion_id=v19_exclusion.id
        JOIN
            product_template_attribute_value ptav
        ON
            ptav.id=v19_exclusion.product_template_attribute_value_id
        JOIN
            product_template_attribute_value excluded
        ON
            excluded.id=v19_exclusion_rel.product_template_attribute_value_id
        WHERE
            v19_exclusion.product_tmpl_id=ptav.product_tmpl_id
            AND excluded.product_tmpl_id=ptav.product_tmpl_id
            AND excluded.id!=ptav.id
        ON CONFLICT DO NOTHING
        """,
    )


def product_pricelist_item(env):
    """
    For compute_price, v19 percentage is equivalent with v20 discount, in that
    case price_discount needs to be set from percent_price. v19 percentage
    ignored rounding, extra fee and margins, a v20 discount applies them: clear
    what a percentage rule may still hold from an earlier formula.
    v19 formula maps to v20 markup: both compute the price from price_discount
    the same way, and unlike a v20 discount rule, a markup rule is never shown
    as a discount on sale order lines (v19 only showed percentage rules so).
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE product_pricelist_item
        SET price_discount=percent_price, price_round=0, price_surcharge=0,
            price_min_margin=0, price_max_margin=0
        WHERE compute_price='percentage'
        """,
    )

    openupgrade.map_values(
        env.cr,
        openupgrade.get_legacy_name("compute_price"),
        "compute_price",
        [("percentage", "discount"), ("formula", "markup")],
        table="product_pricelist_item",
    )


def product_pricelist_item_fixed_price(env):
    """
    v19 used the price of a fixed rule as it is. v20 adds the extra prices of the
    attribute values: all of them for a rule on a template, a category or all
    products, the ones that don't create variants (no_variant) for a rule on a
    variant. Where a rule applies to a product with extra prices, keep the v19 price
    with a formula that doesn't depend on the product: the sales price minus 100%,
    plus the price of the rule as extra fee. Rules per variant wouldn't do: they
    change which rule comes first, and dynamic variants don't exist yet.
    Subscription prices (rules with a plan of sale_subscription) are not covered here
    """
    plan_condition = (
        "AND item.plan_id IS NULL"
        if openupgrade.column_exists(env.cr, "product_pricelist_item", "plan_id")
        else ""
    )
    openupgrade.logged_query(
        env.cr,
        f"""
        WITH extra AS (
            SELECT
                ptav.product_tmpl_id,
                bool_or(attribute.create_variant='no_variant') AS no_variant
            FROM product_template_attribute_value ptav
            JOIN product_template_attribute_line line
                ON line.id=ptav.attribute_line_id
            JOIN product_attribute attribute ON attribute.id=line.attribute_id
            WHERE ptav.ptav_active AND ptav.price_extra != 0
            GROUP BY ptav.product_tmpl_id
        )
        UPDATE product_pricelist_item item
        SET compute_price='markup', price_discount=100,
            price_surcharge=item.fixed_price, fixed_price=0,
            base='list_price', base_pricelist_id=NULL,
            price_round=0, price_min_margin=0, price_max_margin=0
        WHERE item.compute_price='fixed' {plan_condition}
        AND EXISTS (
            SELECT 1 FROM extra
            JOIN product_template template ON template.id=extra.product_tmpl_id
            LEFT JOIN product_category category ON category.id=template.categ_id
            WHERE CASE item.applied_on
                WHEN '0_product_variant' THEN extra.no_variant AND EXISTS (
                    SELECT 1 FROM product_product variant
                    WHERE variant.id=item.product_id
                    AND variant.product_tmpl_id=template.id
                )
                WHEN '1_product' THEN item.product_tmpl_id=template.id
                WHEN '2_product_category' THEN category.parent_path LIKE (
                    SELECT parent.parent_path || '%' FROM product_category parent
                    WHERE parent.id=item.categ_id
                )
                ELSE TRUE
            END
        )
        RETURNING item.id
        """,
    )
    item_ids = [item_id for (item_id,) in env.cr.fetchall()]
    if item_ids:
        openupgrade.message(
            env.cr,
            "product",
            "product_pricelist_item",
            "compute_price",
            "%s fixed prices for products with attribute extra prices are a surcharge "
            "of -100%% with the price as extra fee now, because v20 adds the extra "
            "prices to fixed prices and v19 didn't. Set them to a fixed price again to "
            "add the extra prices (pricelist rules %s)",
            len(item_ids),
            item_ids,
        )


@openupgrade.migrate()
def migrate(env, version):
    product_template_attribute_value_excluded_value_ids(env)
    product_pricelist_item(env)
    product_pricelist_item_fixed_price(env)
