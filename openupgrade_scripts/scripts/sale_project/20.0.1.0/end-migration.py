# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from openupgradelib import openupgrade

from odoo.tools import split_every

_logger = logging.getLogger(__name__)

_BATCH_SIZE = 10000


def account_analytic_line_billable_fields(env):
    """
    Compute billable_type and category_report of the analytic lines that have
    no value yet, now that every module overriding their computation is
    loaded. pre-migration created the columns empty; sale_timesheet already
    filled the timesheets from their v19 billable type.
    """
    AnalyticLine = env["account.analytic.line"]
    billable_type = AnalyticLine._fields["billable_type"]
    category_report = AnalyticLine._fields["category_report"]
    env.cr.execute(
        """
        SELECT id, billable_type IS NULL
        FROM account_analytic_line
        WHERE billable_type IS NULL OR category_report IS NULL
        ORDER BY id
        """
    )
    rows = env.cr.fetchall()
    _logger.info("Computing the billable type of %s analytic lines", len(rows))
    for batch in split_every(_BATCH_SIZE, rows):
        env.add_to_compute(
            billable_type,
            AnalyticLine.browse([line_id for line_id, empty in batch if empty]),
        )
        env.add_to_compute(
            category_report, AnalyticLine.browse([line_id for line_id, _e in batch])
        )
        env.flush_all()
        env.invalidate_all()


@openupgrade.migrate()
def migrate(env, version):
    account_analytic_line_billable_fields(env)
