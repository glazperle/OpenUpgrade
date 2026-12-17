# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_renamed_fields = [
    (
        "purchase.requisition.line",
        "purchase_requisition_line",
        "product_uom_id",
        "uom_id",
    ),
]


def install_purchase_alternative(env):
    """
    Alternative RFQs were part of purchase_requisition in v19 (model, wizard
    and API, the setting group only showed the tab). v20 has them in the new
    module purchase_alternative. Install it, like Odoo does already through
    the renamed bridge purchase_alternative_sale wherever sale_purchase is
    installed, so that every database keeps its alternatives the same way.
    button_install also marks the auto install bridge
    purchase_alternative_stock. purchase_alternative loads after this module
    (it isn't in the module graph yet), its pre-migration moves the data.
    """
    module = env["ir.module.module"].search(
        [("name", "=", "purchase_alternative"), ("state", "=", "uninstalled")]
    )
    if module:
        module.button_install()


def purchase_requisition_line_new_fields(env):
    """
    New sequence (default 10, the value of new lines) and stored amount
    (quantity times unit price, rounded like the currency of the agreement),
    filled here instead of being computed line by line. The unit price is a
    double precision column: round the product as numeric (half up, like
    the currency rounding of the ORM), not as float (half to even).
    """
    if not openupgrade.column_exists(env.cr, "purchase_requisition_line", "sequence"):
        openupgrade.logged_query(
            env.cr,
            """
            ALTER TABLE purchase_requisition_line ADD COLUMN sequence integer;
            UPDATE purchase_requisition_line SET sequence = 10;
            """,
        )
    if openupgrade.column_exists(env.cr, "purchase_requisition_line", "price_subtotal"):
        return
    openupgrade.logged_query(
        env.cr,
        "ALTER TABLE purchase_requisition_line ADD COLUMN price_subtotal numeric",
    )
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE purchase_requisition_line prl
        SET price_subtotal = CASE
            WHEN COALESCE(rc.rounding, 0) > 0
            THEN ROUND(
                (COALESCE(prl.product_qty, 0) * COALESCE(prl.price_unit, 0))::numeric
                / rc.rounding
            ) * rc.rounding
            ELSE (COALESCE(prl.product_qty, 0) * COALESCE(prl.price_unit, 0))::numeric
        END
        FROM purchase_requisition pr
        LEFT JOIN res_currency rc ON rc.id = pr.currency_id
        WHERE pr.id = prl.requisition_id
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    openupgrade.rename_fields(env, _renamed_fields)
    purchase_requisition_line_new_fields(env)
    install_purchase_alternative(env)
