# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

_leave_type_column = openupgrade.get_legacy_name("leave_type_id")
_leave_type_copy_column = openupgrade.get_legacy_name("leave_type_copy_id")


@openupgrade.migrate()
def migrate(env, version):
    # hr.leave.type is merged into hr.work.entry.type; hr_holidays records the
    # source leave type of each work entry type, and of the copies it makes of a
    # type for the companies of other countries. The sandwich and optional days
    # settings of the leave types follow, on the type and on its copies.
    cr = env.cr
    if not openupgrade.column_exists(
        cr, "hr_work_entry_type", _leave_type_column
    ) or not openupgrade.column_exists(
        cr, "hr_leave_type", "l10n_in_is_sandwich_leave"
    ):
        return
    source = sql.SQL("wet.{} = lt.id").format(sql.Identifier(_leave_type_column))
    if openupgrade.column_exists(cr, "hr_work_entry_type", _leave_type_copy_column):
        source = sql.SQL("lt.id IN (wet.{}, wet.{})").format(
            sql.Identifier(_leave_type_column),
            sql.Identifier(_leave_type_copy_column),
        )
    openupgrade.logged_query(
        cr,
        sql.SQL(
            """
            UPDATE hr_work_entry_type wet
            SET l10n_in_is_sandwich_leave = lt.l10n_in_is_sandwich_leave,
                l10n_in_is_limited_to_optional_days =
                    lt.l10n_in_is_limited_to_optional_days
            FROM hr_leave_type lt
            WHERE {}
            """
        ).format(source),
    )
