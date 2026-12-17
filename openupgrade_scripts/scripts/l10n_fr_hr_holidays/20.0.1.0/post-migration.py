# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from openupgradelib import openupgrade
from psycopg2 import sql

_leave_type_column = openupgrade.get_legacy_name("leave_type_id")
_leave_type_copy_column = openupgrade.get_legacy_name("leave_type_copy_id")


@openupgrade.migrate()
def migrate(env, version):
    # The reference time off type (hr.leave.type, merged into hr.work.entry.type
    # in v20) becomes the work entry type it was merged into. hr_holidays records
    # the source leave type of each work entry type, and of the copies it makes of
    # a type for the companies of other countries: the copy of the country of the
    # company comes first, as the company uses it. Without that column, it becomes
    # the work entry type the leave type was linked to in v19 (hr_work_entry_holidays).
    # Otherwise the company keeps the v20 default (legal leave).
    cr = env.cr
    if not openupgrade.column_exists(cr, "res_company", "l10n_fr_reference_leave_type"):
        return
    if openupgrade.column_exists(cr, "hr_work_entry_type", _leave_type_column):
        copy = sql.SQL("NULL")
        if openupgrade.column_exists(cr, "hr_work_entry_type", _leave_type_copy_column):
            copy = sql.SQL(
                """(
                    SELECT wet.id FROM hr_work_entry_type wet
                    JOIN res_partner partner ON partner.id = company.partner_id
                    WHERE wet.{copy} = company.l10n_fr_reference_leave_type
                        AND wet.country_id = partner.country_id
                    ORDER BY wet.id LIMIT 1
                )"""
            ).format(copy=sql.Identifier(_leave_type_copy_column))
        openupgrade.logged_query(
            cr,
            sql.SQL(
                """
                UPDATE res_company company
                SET l10n_fr_reference_work_entry_type = COALESCE(
                    {copy},
                    (
                        SELECT wet.id FROM hr_work_entry_type wet
                        WHERE wet.{original} = company.l10n_fr_reference_leave_type
                        ORDER BY wet.id LIMIT 1
                    )
                )
                WHERE company.l10n_fr_reference_leave_type IS NOT NULL
                    AND EXISTS (
                        SELECT 1 FROM hr_work_entry_type wet
                        WHERE wet.{original} = company.l10n_fr_reference_leave_type
                    )
                """
            ).format(copy=copy, original=sql.Identifier(_leave_type_column)),
        )
    elif openupgrade.column_exists(cr, "hr_leave_type", "work_entry_type_id"):
        openupgrade.logged_query(
            cr,
            """
            UPDATE res_company company
            SET l10n_fr_reference_work_entry_type = leave_type.work_entry_type_id
            FROM hr_leave_type leave_type
            WHERE leave_type.id = company.l10n_fr_reference_leave_type
                AND leave_type.work_entry_type_id IS NOT NULL
            """,
        )
