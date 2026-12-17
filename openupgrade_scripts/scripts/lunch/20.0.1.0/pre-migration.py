# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql


def lunch_times_24h(env):
    """
    The order and notification times are hours of the day (0 to 24) now instead of
    hours with AM/PM. The old range constraints (0 to 12) are dropped first, the ORM
    adds the new ones. The AM/PM columns are kept under their legacy names
    """
    for table, time_column, moment_column, constraint in (
        (
            "lunch_supplier",
            "automatic_email_time",
            "moment",
            "lunch_supplier_automatic_email_time_range",
        ),
        (
            "lunch_alert",
            "notification_time",
            "notification_moment",
            "lunch_alert_notification_time_range",
        ),
    ):
        if not openupgrade.column_exists(env.cr, table, moment_column):
            continue
        openupgrade.logged_query(
            env.cr,
            sql.SQL("ALTER TABLE {} DROP CONSTRAINT IF EXISTS {}").format(
                sql.Identifier(table), sql.Identifier(constraint)
            ),
        )
        openupgrade.logged_query(
            env.cr,
            sql.SQL(
                "UPDATE {table} SET {time} = {time} + 12 WHERE {moment} = 'pm'"
            ).format(
                table=sql.Identifier(table),
                time=sql.Identifier(time_column),
                moment=sql.Identifier(moment_column),
            ),
        )
        openupgrade.rename_columns(env.cr, {table: [(moment_column, None)]})


@openupgrade.migrate()
def migrate(env, version):
    lunch_times_24h(env)
