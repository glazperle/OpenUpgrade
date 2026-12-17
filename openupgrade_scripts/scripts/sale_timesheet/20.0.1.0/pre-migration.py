# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade


def account_analytic_line_billable_type(env):
    """
    timesheet_invoice_type is replaced by billable_type of sale_project. For
    timesheets (lines with a project), v20 computes the same cases as v19 under
    new keys and always reports them as costs, so map the stored values.
    Lines without a value and lines without a project are computed in the
    end-migration of sale_project, whose pre-migration created the columns.
    """
    if not openupgrade.column_exists(
        env.cr, "account_analytic_line", "timesheet_invoice_type"
    ) or not openupgrade.column_exists(
        env.cr, "account_analytic_line", "billable_type"
    ):
        return
    openupgrade.logged_query(
        env.cr,
        """
        UPDATE account_analytic_line
        SET billable_type = CASE timesheet_invoice_type
                WHEN 'billable_time' THEN '04_billable_time'
                WHEN 'timesheet_revenues' THEN '04_billable_time'
                WHEN 'billable_fixed' THEN '02_billable_fixed'
                WHEN 'billable_milestones' THEN '06_billable_milestones'
                WHEN 'billable_manual' THEN '08_billable_manual'
                WHEN 'non_billable' THEN '09_non_billable'
            END,
            category_report = 'costs'
        WHERE project_id IS NOT NULL
            AND billable_type IS NULL
            AND timesheet_invoice_type IN (
                'billable_time', 'timesheet_revenues', 'billable_fixed',
                'billable_milestones', 'billable_manual', 'non_billable'
            )
        """,
    )


@openupgrade.migrate()
def migrate(env, version):
    account_analytic_line_billable_type(env)
