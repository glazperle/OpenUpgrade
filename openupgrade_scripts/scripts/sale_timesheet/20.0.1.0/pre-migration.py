# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade

_billable_types = [
    ("billable_time", "04_billable_time"),
    ("timesheet_revenues", "04_billable_time"),
    ("billable_fixed", "02_billable_fixed"),
    ("billable_milestones", "06_billable_milestones"),
    ("billable_manual", "08_billable_manual"),
    ("non_billable", "09_non_billable"),
    # lines without a project, computed by sale_project
    ("service_revenues", "10_service_revenues"),
    ("other_revenues", "11_other_revenues"),
    ("other_costs", "30_other_costs"),
]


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


def timesheet_filters(env):
    """
    The same change in the saved filters and export templates of the timesheets and
    their report, and the new name of the invoice of a timesheet
    """
    for model in ("account.analytic.line", "timesheets.analysis.report"):
        for old_value, new_value in _billable_types:
            pattern = (
                r"""(['"]timesheet_invoice_type['"]\s*,[^])]*)(['"])"""
                rf"{old_value}\2"
            )
            openupgrade.logged_query(
                env.cr,
                """
                UPDATE ir_filters
                SET domain=regexp_replace(domain, %(pattern)s, %(replacement)s, 'g')
                WHERE model_id=%(model)s AND domain ~ %(pattern)s
                """,
                {
                    "model": model,
                    "pattern": pattern,
                    "replacement": rf"\1\2{new_value}\2",
                },
            )
        openupgrade.rename_field_references(
            env,
            [
                (model, "timesheet_invoice_type", "billable_type"),
                (model, "timesheet_invoice_id", "reinvoice_move_id"),
            ],
        )


@openupgrade.migrate()
def migrate(env, version):
    account_analytic_line_billable_type(env)
    timesheet_filters(env)
