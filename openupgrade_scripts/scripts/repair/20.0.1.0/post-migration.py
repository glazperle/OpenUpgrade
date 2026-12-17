# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def repair_order_invoice_ids(env):
    """
    repair.order#invoice_ids is a stored one2many in v20 (account.move#
    repair_order_id), computed from the invoices of the sale order of the
    repair. The ORM doesn't compute a new one2many, so link the customer
    invoices of the sale order here (same move types as
    sale.order#invoice_ids). An invoice has a single repair: with several
    repairs on one sale order it goes to the repair whose own sale order line
    is invoiced, else to a repair that is not cancelled, else to the first one.
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE account_move am
        SET repair_order_id = invoice2repair.repair_id
        FROM (
            SELECT DISTINCT ON (aml.move_id) aml.move_id, ro.id AS repair_id
            FROM repair_order ro
            JOIN sale_order_line sol ON sol.order_id = ro.sale_order_id
            JOIN sale_order_line_invoice_rel rel ON rel.order_line_id = sol.id
            JOIN account_move_line aml ON aml.id = rel.invoice_line_id
            ORDER BY aml.move_id,
                COALESCE(ro.sale_order_line_id = sol.id, FALSE) DESC,
                ro.state = 'cancel',
                ro.id
        ) invoice2repair
        WHERE am.id = invoice2repair.move_id
        AND am.repair_order_id IS NULL
        AND am.move_type IN ('out_invoice', 'out_refund', 'out_receipt')
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    repair_order_invoice_ids(env)
