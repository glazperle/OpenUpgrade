# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def stock_picking_type_analytic_costs(env):
    """
    v20 books the work order costs of a manufacturing order to its project
    only when the operation type has analytic_costs, which the v20 install sets
    on all manufacturing operation types (data file, compute for new types).
    v19 always booked them: set it on the existing types as well.
    """
    if not openupgrade.column_exists(env.cr, "stock_picking_type", "analytic_costs"):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE stock_picking_type
        SET analytic_costs = TRUE
        WHERE code = 'mrp_operation' AND analytic_costs IS NOT TRUE
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    stock_picking_type_analytic_costs(env)
