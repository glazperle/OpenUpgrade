# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def account_analytic_line_billable_fields(env):
    """
    billable_type and category_report are new stored computed fields, and
    modules loaded after sale_project override their computation
    (sale_timesheet, sale_project_stock, project_sale_expense,
    sale_purchase_project, project_mrp_sale). Create the columns here, so the
    ORM does not compute them for all analytic lines while only the
    computation of sale_project is loaded; end-migration computes them.
    """
    openupgrade.add_fields(
        env,
        [
            (
                "billable_type",
                "account.analytic.line",
                "account_analytic_line",
                "selection",
                False,
                "sale_project",
            ),
            (
                "category_report",
                "account.analytic.line",
                "account_analytic_line",
                "selection",
                False,
                "sale_project",
            ),
        ],
    )


@openupgrade.migrate()
def migrate(env, version):
    account_analytic_line_billable_fields(env)
