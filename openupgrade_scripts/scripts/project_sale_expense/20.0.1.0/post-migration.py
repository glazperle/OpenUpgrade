# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


@openupgrade.migrate()
def migrate(env, version):
    """
    v20 gives the analytic lines of expenses their own category, used by the
    billable type of the project profitability. Set it, then compute the new
    billable type and report category of the lines this module classifies
    (expense category, order lines of expenses); the end-migration of
    sale_project computes the other lines
    """
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE account_analytic_line aal
        SET category = 'expense'
        FROM account_move_line aml
        WHERE aml.id = aal.move_line_id
            AND aml.expense_id IS NOT NULL
            AND aal.category IS DISTINCT FROM 'expense'
        """,
    )
    env.cr.execute(
        """
        SELECT aal.id
        FROM account_analytic_line aal
        LEFT JOIN sale_order_line sol ON sol.id = aal.so_line
        WHERE aal.category = 'expense' OR sol.is_expense
        """
    )
    lines = env["account.analytic.line"].browse([row[0] for row in env.cr.fetchall()])
    if not lines:
        return
    lines.invalidate_recordset(["category"])
    env.add_to_compute(lines._fields["billable_type"], lines)
    env.add_to_compute(lines._fields["category_report"], lines)
    lines.flush_recordset(["billable_type", "category_report"])
