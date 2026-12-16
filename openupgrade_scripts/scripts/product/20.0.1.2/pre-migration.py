# Copyright 2026 Hunki Enterprises BV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json

from openupgradelib import openupgrade, openupgrade_tools

_renamed_xmlids = [
    ("website_sale.group_show_uom_price", "product.group_show_uom_price"),
    ("website_sale.base_unit_action", "product.base_unit_action"),
    ("product.uom_uom_form_view_inherit", "product.uom_uom_view_form"),
]

_renamed_fields = [
    ("product.supplierinfo", "product_supplierinfo", "product_uom_id", "uom_id"),
]

_copied_columns = {
    "product_category": [
        ("complete_name", None, None),
    ],
    "product_pricelist_item": [
        ("compute_price", None, None),
        ("price_discount", None, None),
    ],
}


def copy_columns_once(env, column_spec):
    """copy_columns, skipping columns already copied (second run)"""
    for table, columns in column_spec.items():
        todo = [
            column
            for column in columns
            if openupgrade.column_exists(env.cr, table, column[0])
            and not openupgrade.column_exists(
                env.cr, table, column[1] or openupgrade.get_legacy_name(column[0])
            )
        ]
        if todo:
            openupgrade.copy_columns(env.cr, {table: todo})


def product_base_unit(env):
    """
    website.base.unit of website_sale is product.base.unit of product in v20.
    product loads first, so rename the model and its table here, else product
    creates an empty table and the base units of the products point nowhere.
    """
    if not openupgrade.table_exists(
        env.cr, "website_base_unit"
    ) or openupgrade.table_exists(env.cr, "product_base_unit"):
        return
    openupgrade.rename_models(env.cr, [("website.base.unit", "product.base.unit")])
    openupgrade.rename_tables(env.cr, [("website_base_unit", "product_base_unit")])
    openupgrade.update_module_moved_models(
        env.cr, "product.base.unit", "website_sale", "product"
    )
    for model in ("product.template", "product.product"):
        openupgrade.update_module_moved_fields(
            env.cr,
            model,
            ["base_unit_count", "base_unit_id", "base_unit_name", "base_unit_price"],
            "website_sale",
            "product",
        )


def initialize_stock_light_fields(env):
    """
    The v20 product module got some stock light functionality. If the columns don't
    exist, this DB probably doesn't want this, so initialize columns with values that
    disable it
    """
    if not openupgrade_tools.column_exists(env.cr, "product_template", "is_storable"):
        openupgrade.add_columns(
            env,
            [
                ("product.template", "is_storable", "boolean", False),
            ],
        )
    if not openupgrade_tools.column_exists(env.cr, "product_product", "qty_available"):
        default = None
        if not openupgrade.is_module_installed(env.cr, "stock"):
            # don't prefill when stock is installed so it can recompute only null values
            # to allow preseeing
            default = {str(company.id): 0 for company in env["res.company"].search([])}

        openupgrade.add_columns(
            env,
            [
                ("product.product", "qty_available", "json", json.dumps(default)),
            ],
        )


def product_template_barcode(env):
    """
    Set product.template#barcode from the only active variant, like the v20
    compute (product_variant_ids holds active variants only). A template
    without active variant (archived) takes the barcode of its only variant,
    which the compute sets again when the template is restored.
    """
    if openupgrade.column_exists(env.cr, "product_template", "barcode"):
        return
    openupgrade.add_columns(
        env,
        [
            ("product.template", "barcode", "char"),
        ],
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE product_template
        SET barcode=template2barcode.barcode
        FROM (
            SELECT product_template.id,
                CASE
                    WHEN COUNT(1) FILTER (WHERE product_product.active) = 1
                    THEN MIN(product_product.barcode)
                        FILTER (WHERE product_product.active)
                    ELSE MIN(product_product.barcode)
                END barcode
            FROM product_template
            JOIN product_product ON product_product.product_tmpl_id=product_template.id
            GROUP BY product_template.id
            HAVING COUNT(1) FILTER (WHERE product_product.active) = 1
            OR (
                COUNT(1) FILTER (WHERE product_product.active) = 0
                AND COUNT(1) = 1
            )
        ) template2barcode
        WHERE template2barcode.id=product_template.id
        AND template2barcode.barcode IS NOT NULL
        """,
    )


def product_product_lst_price(env):
    """
    lst_price is stored in v20 (list price of the template plus the extra
    prices of the variant's attribute values). Fill it by SQL, else the ORM
    computes it for every variant.
    """
    if openupgrade.column_exists(env.cr, "product_product", "lst_price"):
        return
    openupgrade.logged_query(
        env.cr, "ALTER TABLE product_product ADD COLUMN lst_price numeric"
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE product_product pp
        SET lst_price = COALESCE(pt.list_price, 0) + COALESCE((
            SELECT SUM(ptav.price_extra)
            FROM product_variant_combination pvc
            JOIN product_template_attribute_value ptav
                ON ptav.id = pvc.product_template_attribute_value_id
            WHERE pvc.product_product_id = pp.id
        ), 0)
        FROM product_template pt
        WHERE pt.id = pp.product_tmpl_id
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.rename_xmlids(env.cr, _renamed_xmlids)
    openupgrade.rename_fields(env, _renamed_fields)
    copy_columns_once(env, _copied_columns)
    product_base_unit(env)
    initialize_stock_light_fields(env)
    product_template_barcode(env)
    product_product_lst_price(env)
