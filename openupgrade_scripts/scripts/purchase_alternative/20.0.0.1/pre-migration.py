# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""
purchase_alternative is new in v20 and gets installed during the migration
(see purchase_requisition), so this script runs on its installation.
"""

from openupgradelib import openupgrade

# demo data of the alternatives, moved from purchase_requisition
_renamed_xmlids = [
    ("purchase_requisition.rfq3", "purchase_alternative.rfq3"),
    ("purchase_requisition.rfq3_line", "purchase_alternative.rfq3_line"),
    ("purchase_requisition.rfq4", "purchase_alternative.rfq4"),
    ("purchase_requisition.rfq4_line", "purchase_alternative.rfq4_line"),
    ("purchase_requisition.rfq_group", "purchase_alternative.rfq_group"),
]

# relation tables of the v19 wizard purchase.requisition.alternative.warning,
# which the v20 wizard purchase.alternative.warning uses with another column
_warning_relation_tables = [
    "warning_purchase_order_rel",
    "warning_purchase_order_alternative_rel",
]


def move_alternatives(env):
    """
    Alternative RFQs (purchase.order.group, purchase_group_id and the company
    subtotal of the lines) were part of purchase_requisition in v19. Move the
    model and the fields, so that the end of the update keeps them with their
    data instead of removing them with purchase_requisition's records.
    """
    openupgrade.update_module_moved_models(
        env.cr, "purchase.order.group", "purchase_requisition", "purchase_alternative"
    )
    openupgrade.update_module_moved_fields(
        env.cr,
        "purchase.order",
        ["alternative_po_ids", "purchase_group_id"],
        "purchase_requisition",
        "purchase_alternative",
    )
    openupgrade.update_module_moved_fields(
        env.cr,
        "purchase.order.line",
        ["company_currency_id", "price_total_cc"],
        "purchase_requisition",
        "purchase_alternative",
    )
    openupgrade.rename_xmlids(env.cr, _renamed_xmlids)


def drop_warning_relation_tables(env):
    """
    The relation tables have the same name in v19 and v20, with the column
    purchase_requisition_alternative_warning_id in v19. Odoo can't add the
    foreign key of the v20 column to them and stops. They only hold rows of a
    transient wizard: drop them, v20 creates them again.
    """
    tables = tuple(
        table
        for table in _warning_relation_tables
        if openupgrade.column_exists(
            env.cr, table, "purchase_requisition_alternative_warning_id"
        )
    )
    if not tables:
        return
    for table in tables:
        openupgrade.logged_query(env.cr, f'DROP TABLE "{table}"')
    openupgrade.logged_query(
        env.cr,
        """
        DELETE FROM ir_model_relation imr
        USING ir_module_module imm
        WHERE imm.id = imr.module AND imm.name = 'purchase_requisition'
        AND imr.name IN %s
        """,
        (tables,),
    )


@openupgrade.migrate(no_version=True)
def migrate(env, version):
    if not openupgrade.table_exists(env.cr, "purchase_order_group"):
        return
    move_alternatives(env)
    drop_warning_relation_tables(env)
