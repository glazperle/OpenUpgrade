# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def sale_order_template_prepayment_percent(env):
    """
    require_payment is gone; v20 asks for a payment when prepayment_percent is
    positive. v19 filled prepayment_percent from the company also for
    templates without online payment, so these would suddenly ask for one.
    """
    if not openupgrade.column_exists(env.cr, "sale_order_template", "require_payment"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE sale_order_template
        SET prepayment_percent = 0
        WHERE require_payment IS NOT TRUE
            AND COALESCE(prepayment_percent, 0) != 0
        """,
    )


def sale_order_template_line_leftover_columns(env):
    """
    v13 had discount and price_unit on template lines, v14 to v19 did not and v20
    has them again. Do not bring the outdated v13 values back.
    """
    for column in ("discount", "price_unit"):
        if openupgrade.column_exists(env.cr, "sale_order_template_line", column):
            openupgrade.rename_columns(
                env.cr, {"sale_order_template_line": [(column, None)]}
            )


@openupgrade.migrate()
def migrate(env, version):
    sale_order_template_line_leftover_columns(env)
    sale_order_template_prepayment_percent(env)
